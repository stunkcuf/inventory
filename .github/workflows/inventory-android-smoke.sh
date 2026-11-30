set -euo pipefail
package=com.stunkcuf.inventorytest
adb install mobile/android/app/build/outputs/apk/release/app-release.apk
adb shell am start -W -n "$package/.MainActivity"

for attempt in {1..20}; do
  adb shell uiautomator dump /sdcard/inventory-device.xml
  adb pull /sdcard/inventory-device.xml inventory-device.xml
  if grep -q 'text="TEST MODE"' inventory-device.xml; then
    adb exec-out screencap -p > inventory-device.png
    exit 0
  fi
  sleep 2
done

adb logcat -d -s AndroidRuntime ReactNativeJS
exit 1
