# Eigene boskoop-Toene: Klangthema setzen und Warntoene einschalten (wie am Mac), Tastenklicks bleiben aus.
# Wer schon ein anderes Klangthema gewaehlt hat, behaelt es.
[ -f /usr/share/sounds/boskoop/index.theme ] || exit 1
X="xfconf-query -c xsettings"
alt=$($X -p /Net/SoundThemeName 2>/dev/null)
case "$alt" in ""|freedesktop|default|LinuxMint|Linux\ Mint|mint|ubuntu|Yaru)
    $X -p /Net/SoundThemeName -n -t string -s boskoop
    $X -p /Net/EnableEventSounds -n -t bool -s true
    $X -p /Net/EnableInputFeedbackSounds -n -t bool -s false ;;
esac
exit 0
