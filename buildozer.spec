[app]
title = STIVIN Network Monitor
package.name = stivinnetwork
package.domain = org.stivin
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0.0
requirements = python3,kivy,requests
orientation = portrait
fullscreen = 0

# Required only for the safe HTTP connectivity probe.
android.permissions = INTERNET,ACCESS_NETWORK_STATE

android.api = 35
android.minapi = 23
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
