set -euo pipefail
mode=$1; minutes=${2:-12.5}; here=$PWD/scripts/io; R=$HOME/inputowner; mkdir -p $R/app/base $R/out io-out
v=0.2.53-nightly.3; f=Ardia-$v-linux-x64.tar.xz
(curl -fsSL --retry 3 -o /tmp/$f https://github.com/ardia-browser/ardia/releases/download/v$v/$f && curl -fsSL https://github.com/ardia-browser/ardia/releases/download/v$v/$f.sha256 | awk '{print $1"  /tmp/'$f'"}' | sha256sum -c && tar -xJf /tmp/$f -C /tmp && mv /tmp/ardia/* $R/app/base/) & a=$!
(sudo apt-get update -qq && sudo apt-get install -y -qq --no-install-recommends sway grim wtype elfutils gnome-keyring dbus python3-dbus python3-gi libxkbcommon0 gcc fonts-dejavu-core >/tmp/apt.log 2>&1 || { tail -20 /tmp/apt.log; exit 1; }) & b=$!
wait $a; wait $b
gcc -shared -fPIC -O1 -o $R/slow.so $here/slow.c -ldl
node -e 'import(process.cwd()+"/scripts/linux/smoke-gpui.mjs").then(m=>m.seedSession(process.argv[1]))' $R
ls $R; cat > /tmp/run.sh <<'S'
set -u; mode=$1; minutes=$2; here=$3; R=$HOME/inputowner
if [ "$mode" = stall ]; then
  cat > /tmp/sys.conf <<X
<busconfig><type>system</type><listen>unix:path=/tmp/stalled-system</listen><auth>EXTERNAL</auth><policy context="default"><allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/></policy></busconfig>
X
  dbus-daemon --config-file=/tmp/sys.conf --fork
  export DBUS_SYSTEM_BUS_ADDRESS=unix:path=/tmp/stalled-system
  python3 $here/stall.py "$DBUS_SYSTEM_BUS_ADDRESS" org.freedesktop.UPower org.freedesktop.login1 org.freedesktop.NetworkManager org.freedesktop.GeoClue2 org.bluez org.freedesktop.PolicyKit1 org.freedesktop.UPower.PowerProfiles org.freedesktop.RealtimeKit1 > /tmp/stall-system.log 2>&1 &
  python3 $here/stall.py "$DBUS_SESSION_BUS_ADDRESS" org.freedesktop.secrets org.freedesktop.portal.Desktop org.freedesktop.Notifications org.kde.kwalletd5 org.kde.kwalletd6 org.a11y.Bus org.gnome.SessionManager org.freedesktop.ScreenSaver org.freedesktop.FileManager1 org.kde.StatusNotifierWatcher org.gnome.evolution.dataserver.Sources5 ca.desrt.dconf org.freedesktop.portal.Settings > /tmp/stall-session.log 2>&1 &
  sleep 2; head -2 /tmp/stall-system.log /tmp/stall-session.log
else
  printf ci | gnome-keyring-daemon --unlock --components=secrets >/dev/null
fi
cd $here; python3 freeze.py $mode $minutes
S
rc=0; dbus-run-session -- bash /tmp/run.sh $mode $minutes $here || rc=$?
echo "== swallowed calls"; cat /tmp/stall-*.log 2>/dev/null | awk '{print $3,$4}' | sort | uniq -c | sort -rn | head -40 || true
echo "== main-thread disk syncs"; grep -h "main-thread" $R/out/$mode/slow.log 2>/dev/null | sed -E 's#^[0-9]+ ##; s#/[^ ]*/data/#…/#' | sort | uniq -c | sort -rn | head -30 || true; head -60 $R/out/$mode/slow.log 2>/dev/null || true
echo "== app log"; grep -iE "stall|froze|freeze|hang|timed out|timeout|block" $R/out/$mode/ardia.log | cut -c1-220 | tail -40 || true
tail -5 $R/out/$mode/ardia.log | cut -c1-300; exit $rc
