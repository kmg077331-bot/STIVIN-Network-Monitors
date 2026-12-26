# STIVIN Network Monitor

A safe Kivy starter app with only:
- Captive Portal Status
- Session Information (non-sensitive status and portal host only)
- Activity Logs

It does **not** guess passwords or voucher codes, submit credentials, or automate portal sign-in.

## Build on GitHub Actions using your phone
1. Create a GitHub repository and upload these project files.
2. Open the repository's **Actions** tab.
3. Select **Build STIVIN APK** and tap **Run workflow**.
4. When the workflow finishes, open its run and download the `STIVIN-Network-Monitor-APK` artifact.
5. Extract the ZIP and install the APK on your Android phone.

The app uses a harmless HTTP connectivity probe. Captive portal detection can vary by router and Android version; a failed probe does not prove that the Wi-Fi is broken.
