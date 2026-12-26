// SPDX-License-Identifier: GPL-2.0-only
/*
 * SMBus driver for ACPI Embedded Controller (v0.1)
 *
 * Copyright (c) 2007 Alexey Starikovskiy
 */

#define pr_fmt(fmt) "ACPI: " fmt

#include <linux/acpi.h>
#include <linux/wait.h>
#include <linux/slab.h>
#include <linux/delay.h>
#include <linux/module.h>
#include <linux/interrupt.h>
#include <linux/platform_device.h>

#include <linux/version.h>
#include <linux/workqueue.h>
#include <linux/debugfs.h>
#include <linux/uaccess.h>
#include <linux/moduleparam.h>
#include <linux/sysfs.h>
#include "sbshc.h"

/* boskoop: aus drivers/acpi/internal.h (exportiert, aber nicht in den oeffentlichen Headern) */
struct acpi_ec;
typedef int (*acpi_ec_query_func) (void *data);
int acpi_ec_add_query_handler(struct acpi_ec *ec, u8 query_bit,
			      acpi_handle handle, acpi_ec_query_func func,
			      void *data);
void acpi_ec_remove_query_handler(struct acpi_ec *ec, u8 query_bit);

#define ACPI_SMB_HC_CLASS	"smbus_host_ctl"
#define ACPI_SMB_HC_DEVICE_NAME	"ACPI SMBus HC"

struct acpi_smb_hc {
	struct acpi_ec *ec;
	struct mutex lock;
	wait_queue_head_t wait;
	u8 offset;
	u8 query_bit;
	smbus_alarm_callback callback;
	void *context;
	bool done;
	struct work_struct alarm_work;		/* boskoop */
	struct delayed_work rueckruf_work;	/* boskoop: Rueckruf hoechstens alle RUECKRUF_ABSTAND */
	unsigned long rueckruf_zuletzt;
};

#define RUECKRUF_ABSTAND (2 * HZ)

/* boskoop: Kernel bis 6.x: acpi_driver, ab 7.0: platform_driver */
#if LINUX_VERSION_CODE >= KERNEL_VERSION(7, 0, 0)
static int acpi_smbus_hc_probe(struct platform_device *pdev);
static void acpi_smbus_hc_remove(struct platform_device *pdev);
#else
static int acpi_smbus_hc_add(struct acpi_device *device);
static void acpi_smbus_hc_remove(struct acpi_device *device);
#endif

static const struct acpi_device_id sbs_device_ids[] = {
	{"ACPI0001", 0},
	{"ACPI0005", 0},
	{"", 0},
};

MODULE_DEVICE_TABLE(acpi, sbs_device_ids);

#if LINUX_VERSION_CODE >= KERNEL_VERSION(7, 0, 0)
static struct platform_driver acpi_smb_hc_driver = {
	.probe = acpi_smbus_hc_probe,
	.remove = acpi_smbus_hc_remove,
	.driver = {
		.name = "acpi-smbus-hc",
		.acpi_match_table = sbs_device_ids,
	},
};
#else
static struct acpi_driver acpi_smb_hc_driver = {
	.name = "smbus_hc",
	.class = ACPI_SMB_HC_CLASS,
	.ids = sbs_device_ids,
	.ops = {
		.add = acpi_smbus_hc_add,
		.remove = acpi_smbus_hc_remove,
		},
};
#endif

union acpi_smb_status {
	u8 raw;
	struct {
		u8 status:5;
		u8 reserved:1;
		u8 alarm:1;
		u8 done:1;
	} fields;
};

enum acpi_smb_status_codes {
	SMBUS_OK = 0,
	SMBUS_UNKNOWN_FAILURE = 0x07,
	SMBUS_DEVICE_ADDRESS_NACK = 0x10,
	SMBUS_DEVICE_ERROR = 0x11,
	SMBUS_DEVICE_COMMAND_ACCESS_DENIED = 0x12,
	SMBUS_UNKNOWN_ERROR = 0x13,
	SMBUS_DEVICE_ACCESS_DENIED = 0x17,
	SMBUS_TIMEOUT = 0x18,
	SMBUS_HOST_UNSUPPORTED_PROTOCOL = 0x19,
	SMBUS_BUSY = 0x1a,
	SMBUS_PEC_ERROR = 0x1f,
};

enum acpi_smb_offset {
	ACPI_SMB_PROTOCOL = 0,	/* protocol, PEC */
	ACPI_SMB_STATUS = 1,	/* status */
	ACPI_SMB_ADDRESS = 2,	/* address */
	ACPI_SMB_COMMAND = 3,	/* command */
	ACPI_SMB_DATA = 4,	/* 32 data registers */
	ACPI_SMB_BLOCK_COUNT = 0x24,	/* number of data bytes */
	ACPI_SMB_ALARM_ADDRESS = 0x25,	/* alarm address */
	ACPI_SMB_ALARM_DATA = 0x26,	/* 2 bytes alarm data */
};

static inline int smb_hc_read(struct acpi_smb_hc *hc, u8 address, u8 *data)
{
	return ec_read(hc->offset + address, data);
}

static inline int smb_hc_write(struct acpi_smb_hc *hc, u8 address, u8 data)
{
	return ec_write(hc->offset + address, data);
}

static int wait_transaction_complete(struct acpi_smb_hc *hc, int timeout)
{
	if (wait_event_timeout(hc->wait, hc->done, msecs_to_jiffies(timeout)))
		return 0;
	return -ETIME;
}

static int acpi_smbus_transaction(struct acpi_smb_hc *hc, u8 protocol,
				  u8 address, u8 command, u8 *data, u8 length)
{
	int ret = -EFAULT, i;
	u8 temp, sz = 0;

	if (!hc) {
		pr_err("host controller is not configured\n");
		return ret;
	}

	mutex_lock(&hc->lock);
	hc->done = false;
	if (smb_hc_read(hc, ACPI_SMB_PROTOCOL, &temp))
		goto end;
	if (temp) {
		ret = -EBUSY;
		goto end;
	}
	smb_hc_write(hc, ACPI_SMB_COMMAND, command);
	if (!(protocol & 0x01)) {
		smb_hc_write(hc, ACPI_SMB_BLOCK_COUNT, length);
		for (i = 0; i < length; ++i)
			smb_hc_write(hc, ACPI_SMB_DATA + i, data[i]);
	}
	smb_hc_write(hc, ACPI_SMB_ADDRESS, address << 1);
	smb_hc_write(hc, ACPI_SMB_PROTOCOL, protocol);
	/*
	 * Wait for completion. Save the status code, data size,
	 * and data into the return package (if required by the protocol).
	 */
	ret = wait_transaction_complete(hc, 1000);
	if (ret || !(protocol & 0x01))
		goto end;
	switch (protocol) {
	case SMBUS_RECEIVE_BYTE:
	case SMBUS_READ_BYTE:
		sz = 1;
		break;
	case SMBUS_READ_WORD:
		sz = 2;
		break;
	case SMBUS_READ_BLOCK:
		if (smb_hc_read(hc, ACPI_SMB_BLOCK_COUNT, &sz)) {
			ret = -EFAULT;
			goto end;
		}
		sz &= 0x1f;
		break;
	}
	for (i = 0; i < sz; ++i)
		smb_hc_read(hc, ACPI_SMB_DATA + i, &data[i]);
      end:
	mutex_unlock(&hc->lock);
	return ret;
}

int acpi_smbus_read(struct acpi_smb_hc *hc, u8 protocol, u8 address,
		    u8 command, u8 *data)
{
	return acpi_smbus_transaction(hc, protocol, address, command, data, 0);
}

EXPORT_SYMBOL_GPL(acpi_smbus_read);

int acpi_smbus_write(struct acpi_smb_hc *hc, u8 protocol, u8 address,
		     u8 command, u8 *data, u8 length)
{
	return acpi_smbus_transaction(hc, protocol, address, command, data, length);
}

EXPORT_SYMBOL_GPL(acpi_smbus_write);

int acpi_smbus_register_callback(struct acpi_smb_hc *hc,
				 smbus_alarm_callback callback, void *context)
{
	mutex_lock(&hc->lock);
	hc->callback = callback;
	hc->context = context;
	mutex_unlock(&hc->lock);
	return 0;
}

EXPORT_SYMBOL_GPL(acpi_smbus_register_callback);

int acpi_smbus_unregister_callback(struct acpi_smb_hc *hc)
{
	mutex_lock(&hc->lock);
	hc->callback = NULL;
	hc->context = NULL;
	mutex_unlock(&hc->lock);
	acpi_os_wait_events_complete();
	return 0;
}

EXPORT_SYMBOL_GPL(acpi_smbus_unregister_callback);

static inline void acpi_smbus_callback(void *context)
{
	struct acpi_smb_hc *hc = context;
	if (hc->callback)
		hc->callback(hc->context);
}

/*
 * boskoop: Der Alarm wird nicht mehr im EC-Abfrage-Kontext behandelt, sondern in einer eigenen Arbeit.
 *
 * Vorher nahm smbus_alarm() hc->lock im Arbeitskontext der EC-Abfragen (kec_query, hoechstens ec_max_queries
 * je CPU). acpi_smbus_transaction() haelt hc->lock aber, waehrend es auf die Fertig-Meldung wartet, und die kommt
 * selbst nur ueber eine EC-Abfrage. Melden die Akkus Alarme schneller, als Transaktionen fertig werden (MacBook4,1:
 * Hunderte pro Sekunde), belegen wartende smbus_alarm() alle kec_query-Plaetze; jede Transaktion laeuft dann in
 * die Sekunde Wartezeit, die Akkuwerte frieren ein und die Last steigt ohne Ende (gemessen: 31 haengende
 * Arbeiten mit ec_max_queries=16, 250 mit 128; Akkustand minutenlang unveraendert).
 *
 * Jetzt blockiert smbus_alarm() nie: Es setzt nur "fertig" und stoesst bei einem Alarm eine einzige
 * Arbeit an (mehrere Alarme fallen zusammen). Die Arbeit liest den Alarm unter hc->lock und loescht ihn.
 *
 * Der Rueckruf des Akkutreibers (sbs liest danach Ladegeraet und alle Akkus neu, gut ein Dutzend Transaktionen)
 * laeuft hoechstens alle 2 Sekunden: Der Akku dieser Macs meldet Alarme fast ununterbrochen, und jedes Neulesen
 * loest selbst wieder Meldungen aus (MacBook4,1 ohne Bremse: 4600 Meldungen pro Sekunde). Netzteil an/ab
 * erscheint so spaetestens nach 2 Sekunden.
 */
static void smbus_rueckruf_work(struct work_struct *work)
{
	struct acpi_smb_hc *hc = container_of(to_delayed_work(work), struct acpi_smb_hc, rueckruf_work);

	hc->rueckruf_zuletzt = jiffies;
	acpi_os_execute(OSL_NOTIFY_HANDLER, acpi_smbus_callback, hc);
}

static void smbus_rueckruf_planen(struct acpi_smb_hc *hc)
{
	unsigned long frei = hc->rueckruf_zuletzt + RUECKRUF_ABSTAND;

	if (delayed_work_pending(&hc->rueckruf_work))
		return;
	schedule_delayed_work(&hc->rueckruf_work,
			      time_after(frei, jiffies) ? frei - jiffies : 0);
}
static void smbus_alarm_work(struct work_struct *work)
{
	struct acpi_smb_hc *hc = container_of(work, struct acpi_smb_hc, alarm_work);
	union acpi_smb_status status;
	u8 address;

	mutex_lock(&hc->lock);
	if (smb_hc_read(hc, ACPI_SMB_STATUS, &status.raw) || !status.fields.alarm) {
		mutex_unlock(&hc->lock);
		return;
	}
	smb_hc_read(hc, ACPI_SMB_ALARM_ADDRESS, &address);
	status.fields.alarm = 0;
	smb_hc_write(hc, ACPI_SMB_STATUS, status.raw);
	/* We are only interested in events coming from known devices */
	switch (address >> 1) {
		case ACPI_SBS_CHARGER:
		case ACPI_SBS_MANAGER:
		case ACPI_SBS_BATTERY:
			smbus_rueckruf_planen(hc);
	}
	mutex_unlock(&hc->lock);
}

static int smbus_alarm(void *context)
{
	struct acpi_smb_hc *hc = context;
	union acpi_smb_status status;
	if (smb_hc_read(hc, ACPI_SMB_STATUS, &status.raw))
		return 0;
	/* Check if it is only a completion notify */
	if (status.fields.done && status.fields.status == SMBUS_OK) {
		hc->done = true;
		wake_up(&hc->wait);
	}
	if (status.fields.alarm)
		schedule_work(&hc->alarm_work);
	return 0;
}


/*
 * boskoop: Versuchsschalter fuer ein Ladelimit (MacBooks 2006-2008 haben im SMC keinen Schluessel BCLM).
 * Der SMC dieser Macs spielt auf dem Akku-Bus ein Smart-Battery-Ladegeraet (Adresse 0x09). Der Standard
 * (Smart Battery Charger 1.1) kennt ChargerMode (0x12) Bit 0 INHIBIT_CHARGE und ChargingCurrent (0x14).
 * Ob Apples SMC sie befolgt, ist unbekannt: diese Datei ist zum Ausprobieren, nur fuer root.
 *
 *   cat  /sys/kernel/debug/boskoop-sbshc/lader      Ladegeraet- und Akku-Register lesen
 *   echo sperren > .../lader     ChargerMode = INHIBIT_CHARGE
 *   echo frei    > .../lader     ChargerMode = 0
 *   echo strom N > .../lader     ChargingCurrent (mA) ans Ladegeraet
 *   echo akku-ruhig > .../lader  Akku: BatteryMode Bit 14 (keine Ladewuensche mehr ans Ladegeraet senden)
 *   echo akku-normal > .../lader Akku: BatteryMode Bit 14 aus
 */
static struct acpi_smb_hc *versuch_hc;
static struct dentry *versuch_dir;

static int versuch_wort(u8 adr, u8 cmd, int *wert)
{
	u8 d[32] = { 0 };
	int r = acpi_smbus_read(versuch_hc, SMBUS_READ_WORD, adr, cmd, d);

	*wert = d[0] | (d[1] << 8);
	return r;
}

static ssize_t versuch_lesen(struct file *f, char __user *buf, size_t n, loff_t *pos)
{
	static const struct { u8 adr, cmd; const char *name; } reg[] = {
		{ 0x09, 0x11, "lader ChargerSpecInfo" },
		{ 0x09, 0x13, "lader ChargerStatus" },
		{ 0x09, 0x14, "lader ChargingCurrent" },
		{ 0x09, 0x15, "lader ChargingVoltage" },
		{ 0x0b, 0x03, "akku BatteryMode" },
		{ 0x0b, 0x0a, "akku Current" },
		{ 0x0b, 0x0d, "akku RelativeStateOfCharge" },
		{ 0x0b, 0x14, "akku ChargingCurrent" },
		{ 0x0b, 0x15, "akku ChargingVoltage" },
		{ 0x0b, 0x16, "akku BatteryStatus" },
	};
	char *t;
	int i, l = 0, w, r;
	ssize_t ret;

	t = kzalloc(2048, GFP_KERNEL);
	if (!t)
		return -ENOMEM;
	for (i = 0; i < ARRAY_SIZE(reg); i++) {
		r = versuch_wort(reg[i].adr, reg[i].cmd, &w);
		if (r)
			l += scnprintf(t + l, 2048 - l, "%-28s fehler %d\n", reg[i].name, r);
		else
			l += scnprintf(t + l, 2048 - l, "%-28s 0x%04x %d\n", reg[i].name, w, (s16)w);
	}
	ret = simple_read_from_buffer(buf, n, pos, t, l);
	kfree(t);
	return ret;
}

static ssize_t versuch_schreiben(struct file *f, const char __user *buf, size_t n, loff_t *pos)
{
	char t[32];
	u8 d[2];
	int w, r;
	unsigned int ma;

	if (n == 0 || n >= sizeof(t))
		return -EINVAL;
	if (copy_from_user(t, buf, n))
		return -EFAULT;
	t[n] = 0;
	strim(t);
	if (!strcmp(t, "sperren") || !strcmp(t, "frei")) {
		d[0] = t[0] == 's' ? 0x01 : 0x00;
		d[1] = 0;
		r = acpi_smbus_write(versuch_hc, SMBUS_WRITE_WORD, 0x09, 0x12, d, 2);
	} else if (sscanf(t, "strom %u", &ma) == 1 && ma <= 6000) {
		d[0] = ma & 0xff;
		d[1] = ma >> 8;
		r = acpi_smbus_write(versuch_hc, SMBUS_WRITE_WORD, 0x09, 0x14, d, 2);
	} else if (!strcmp(t, "akku-ruhig") || !strcmp(t, "akku-normal")) {
		r = versuch_wort(0x0b, 0x03, &w);
		if (r)
			return r;
		w = t[5] == 'r' ? (w | 0x4000) : (w & ~0x4000);
		d[0] = w & 0xff;
		d[1] = (w >> 8) & 0xff;
		r = acpi_smbus_write(versuch_hc, SMBUS_WRITE_WORD, 0x0b, 0x03, d, 2);
	} else {
		return -EINVAL;
	}
	pr_info("boskoop-sbshc: Versuch '%s' -> %d\n", t, r);
	return r ? r : n;
}

static const struct file_operations versuch_fops = {
	.owner = THIS_MODULE,
	.read = versuch_lesen,
	.write = versuch_schreiben,
	.llseek = default_llseek,
};

/*
 * boskoop: Ladelimit fuer den Alltag. /sys/module/sbshc/parameters/lader_sperre
 *   echo Y > ...  Laden anhalten (ChargerMode INHIBIT_CHARGE), echo N > ...  wieder laden
 *   cat ...       Y/N laut ChargerStatus Bit 0 (CHARGE_INHIBITED) des Ladegeraets
 * Gemessen am MacBook4,1 (2026-12-26): Ladestrom faellt binnen 15 s von 2,1 A auf 0, nach N laedt er sofort
 * weiter. Der SMC vergisst die Sperre, wenn das Netzteil neu eingesteckt wird; akku-limit-sbs setzt sie dann neu.
 */
static bool lader_sperre_soll;

static int lader_sperre_schreiben(bool an)
{
	u8 d[2] = { an ? 0x01 : 0x00, 0 };

	if (!versuch_hc)
		return -ENODEV;
	return acpi_smbus_write(versuch_hc, SMBUS_WRITE_WORD, ACPI_SBS_CHARGER, 0x12, d, 2);
}

static int lader_sperre_set(const char *val, const struct kernel_param *kp)
{
	bool an;
	int r = kstrtobool(val, &an);

	if (r)
		return r;
	lader_sperre_soll = an;
	if (!versuch_hc)
		return 0;	/* wird beim Erkennen des Busses gesetzt */
	return lader_sperre_schreiben(an);
}

static int lader_sperre_get(char *buf, const struct kernel_param *kp)
{
	int w;

	if (versuch_hc && !versuch_wort(ACPI_SBS_CHARGER, 0x13, &w))
		return sysfs_emit(buf, "%c\n", (w & 0x0001) ? 'Y' : 'N');
	return sysfs_emit(buf, "%c\n", lader_sperre_soll ? 'Y' : 'N');
}

static const struct kernel_param_ops lader_sperre_ops = {
	.set = lader_sperre_set,
	.get = lader_sperre_get,
};
module_param_cb(lader_sperre, &lader_sperre_ops, NULL, 0644);
MODULE_PARM_DESC(lader_sperre, "Laden anhalten (Y) oder erlauben (N), Smart-Battery-Ladegeraet");

static void versuch_an(struct acpi_smb_hc *hc)
{
	if (versuch_hc)
		return;
	versuch_hc = hc;
	if (lader_sperre_soll)
		lader_sperre_schreiben(true);
	versuch_dir = debugfs_create_dir("boskoop-sbshc", NULL);
	debugfs_create_file("lader", 0600, versuch_dir, NULL, &versuch_fops);
}

static void versuch_aus(struct acpi_smb_hc *hc)
{
	if (versuch_hc != hc)
		return;
	if (lader_sperre_soll)
		lader_sperre_schreiben(false);	/* ohne Treiber niemand, der die Sperre wieder loest */
	debugfs_remove_recursive(versuch_dir);
	versuch_dir = NULL;
	versuch_hc = NULL;
}

#if LINUX_VERSION_CODE >= KERNEL_VERSION(7, 0, 0)
static int acpi_smbus_hc_probe(struct platform_device *pdev)
{
	struct acpi_device *device = ACPI_COMPANION(&pdev->dev);
	int status;
	unsigned long long val;
	struct acpi_smb_hc *hc;

	if (!device)
		return -ENODEV;

	status = acpi_evaluate_integer(device->handle, "_EC", NULL, &val);
	if (ACPI_FAILURE(status)) {
		pr_err("error obtaining _EC.\n");
		return -EIO;
	}

#ifdef acpi_device_class	/* boskoop: ab 7.1 setzt der Kernel das hier nicht mehr */
	strscpy(acpi_device_name(device), ACPI_SMB_HC_DEVICE_NAME);
	strscpy(acpi_device_class(device), ACPI_SMB_HC_CLASS);
#endif

	hc = kzalloc(sizeof(*hc), GFP_KERNEL);
	if (!hc)
		return -ENOMEM;
	mutex_init(&hc->lock);
	INIT_WORK(&hc->alarm_work, smbus_alarm_work);
	INIT_DELAYED_WORK(&hc->rueckruf_work, smbus_rueckruf_work);
	hc->rueckruf_zuletzt = jiffies - RUECKRUF_ABSTAND;
	init_waitqueue_head(&hc->wait);

	platform_set_drvdata(pdev, hc);

	hc->ec = dev_get_drvdata(pdev->dev.parent);
	hc->offset = (val >> 8) & 0xff;
	hc->query_bit = val & 0xff;

	acpi_ec_add_query_handler(hc->ec, hc->query_bit, NULL, smbus_alarm, hc);
	dev_info(&device->dev, "SBS HC: offset = 0x%0x, query_bit = 0x%0x\n",
		 hc->offset, hc->query_bit);
	versuch_an(hc);

	return 0;
}

static void acpi_smbus_hc_remove(struct platform_device *pdev)
{
	struct acpi_smb_hc *hc = platform_get_drvdata(pdev);

	versuch_aus(hc);
	acpi_ec_remove_query_handler(hc->ec, hc->query_bit);
	cancel_work_sync(&hc->alarm_work);
	cancel_delayed_work_sync(&hc->rueckruf_work);
	acpi_os_wait_events_complete();
	kfree(hc);
}

module_platform_driver(acpi_smb_hc_driver);
#else
static int acpi_smbus_hc_add(struct acpi_device *device)
{
	int status;
	unsigned long long val;
	struct acpi_smb_hc *hc;

	if (!device)
		return -EINVAL;

	status = acpi_evaluate_integer(device->handle, "_EC", NULL, &val);
	if (ACPI_FAILURE(status)) {
		pr_err("error obtaining _EC.\n");
		return -EIO;
	}

	strscpy(acpi_device_name(device), ACPI_SMB_HC_DEVICE_NAME);
	strscpy(acpi_device_class(device), ACPI_SMB_HC_CLASS);

	hc = kzalloc(sizeof(*hc), GFP_KERNEL);
	if (!hc)
		return -ENOMEM;
	mutex_init(&hc->lock);
	INIT_WORK(&hc->alarm_work, smbus_alarm_work);
	INIT_DELAYED_WORK(&hc->rueckruf_work, smbus_rueckruf_work);
	hc->rueckruf_zuletzt = jiffies - RUECKRUF_ABSTAND;
	init_waitqueue_head(&hc->wait);

	hc->ec = acpi_driver_data(acpi_dev_parent(device));
	hc->offset = (val >> 8) & 0xff;
	hc->query_bit = val & 0xff;
	device->driver_data = hc;

	acpi_ec_add_query_handler(hc->ec, hc->query_bit, NULL, smbus_alarm, hc);
	dev_info(&device->dev, "SBS HC: offset = 0x%0x, query_bit = 0x%0x\n",
		 hc->offset, hc->query_bit);
	versuch_an(hc);

	return 0;
}

static void acpi_smbus_hc_remove(struct acpi_device *device)
{
	struct acpi_smb_hc *hc;

	if (!device)
		return;

	hc = acpi_driver_data(device);
	versuch_aus(hc);
	acpi_ec_remove_query_handler(hc->ec, hc->query_bit);
	cancel_work_sync(&hc->alarm_work);
	cancel_delayed_work_sync(&hc->rueckruf_work);
	acpi_os_wait_events_complete();
	kfree(hc);
	device->driver_data = NULL;
}

module_acpi_driver(acpi_smb_hc_driver);
#endif

MODULE_LICENSE("GPL");
MODULE_AUTHOR("Alexey Starikovskiy");
MODULE_DESCRIPTION("ACPI SMBus HC driver (boskoop: Alarm ausserhalb der EC-Abfragen)");
MODULE_VERSION("1.2-boskoop");
