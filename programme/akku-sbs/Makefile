# boskoop: gepatchter sbshc (Smart-Battery-Bus der MacBooks 2006-2008), gebaut von DKMS
obj-m := sbshc.o
KVER ?= $(shell uname -r)
KDIR ?= /lib/modules/$(KVER)/build

all:
	$(MAKE) -C $(KDIR) M=$(CURDIR) modules
clean:
	$(MAKE) -C $(KDIR) M=$(CURDIR) clean
