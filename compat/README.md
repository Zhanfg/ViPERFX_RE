# Dolby / ViPER AIDL NoMount compatibility (experimental)

For PJZ110 Android 17, Dolby 1.1.0 relaxed-audio and official ViPER AIDL v2.1.2. The default branch is untouched. This builder combines local user-supplied inputs into ONE Dolby module; no standalone ViPER service script, directory bind mounts, or audio process kills are added. It preserves Dolby boot protection and adds the official ViPER libraries, policy, effect entries and device-port bindings. The standalone ViPER must be disabled and the phone rebooted before installing; do not re-enable it alongside the combined module. No binary or Dolby input is committed.

Usage: python3 compat/build_pair.py DOLBY.zip ViPER4Android-RE-AIDL-v2.1.2.zip output.zip

Test: cd compat && python3 -m unittest -v

Not validated on hardware. Check NoMount loading of new libraries, actual Audio HAL config source (ODM versus SKU), viper.control service registration (static policy only; no vendor_service_contexts overlay), AudioFlinger effect chain, APEX library visibility and stability. If ViPER cannot register, do not kill audio processes or relax SELinux; collect logs. The combined design disables both effects together if Dolby protection activates. Keep original packages and recovery available.
