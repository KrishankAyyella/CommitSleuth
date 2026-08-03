# 30-Bug Labeling Packets

For each bug: decide the TRUE root-cause file, whether it equals the fixed file, and the bug class. ~10 min each.


---

## 1. Bug 196743 — iwlwifi: adding too many link-layer multicast addresses produces a warning - WIFILNX-1329

- **Component:** network-wireless  |  **Kernel:** 4.12.8  |  **Reported:** 2017-08-23 14:47 UTC by regwz
- **Fixed file:** `drivers/net/wireless/intel/iwlwifi/mvm/mac80211.c`  |  **Fixed fn:** iwl_mvm_mc_iface_iterator
- **Crash names files:** drivers/net/wireless/intel/iwlwifi/pcie/tx.c
- **URL:** n/a

**Description (excerpt):** Adding a multicast address to a device that has at least 50 of them already present produces a warning. The addresses were added using the script below: #!/bin/bash for i in {0..255} do hex=$(printf '%02x' $i) ip maddress add 33:33:ff:00:00:$hex dev wlp4s0 done Command MCAST_FILTER_CMD (0x1d0) is too large (328 bytes) ------------[ cut here ]------------ WARNING: CPU: 0 PID: 3839 at drivers/net/wireless/intel/iwlwifi/pcie/tx.c:1526 iwl_pcie_enqueue_hcmd+0x8d8/0xb00 [iwlwifi] Modules linked in: nfnetlink_queue nfnetlink_log nfnetlink bluetooth ecdh_generic fuse ctr ccm nf_conntrack_ipv6 nf_defrag_ipv6 nf_conntrack_ipv4 nf_defrag_ipv4 xt_conntrack nf_conntrack libcrc32c crc32c_generic ip6table

**Patch (excerpt):**
```
From d9d00ee49a82e2deac818729c019bb21f6f675c1 Mon Sep 17 00:00:00 2001 From: Luca Coelho <luciano.coelho@intel.com> Date: Fri, 1 Sep 2017 17:59:15 +0300 Subject: [PATCH] iwlwifi: mvm: use IWL_HCMD_NOCOPY for MCAST_FILTER_CMD The MCAST_FILTER_CMD can get quite large when we have many mcast addresses to set (we support up to 255). So the command should be send as NOCOPY to prevent a warning caused by too-long commands: WARNING: CPU: 0 PID: 9700 at /root/iwlwifi/stack-dev/drivers/net/wireless/intel/iwlwifi/pcie/tx.c:1550 iwl_pcie_enqueue_hcmd+0x8c7/0xb40 [iwlwifi] Command MCAST_FILTER_CMD (0x1d0) is too large (328 bytes) This fixes: https://bugzilla.kernel.org/show_bug.cgi?id=196743 Reported-by
```

---

## 2. Bug 120591 — BUG() in dmesg after loading nouveau module

- **Component:** Video  |  **Kernel:** 4.7-rc3  |  **Reported:** 2016-06-18 16:17 UTC by Dmitrii Tcvetkov
- **Fixed file:** `drivers/gpu/drm/nouveau/nouveau_fbcon.c`  |  **Fixed fn:** nouveau_fbcon_init
- **URL:** n/a

**Description (excerpt):** Created attachment 220561 [details] dmesg OS: Arch Linux Video adapter: GeForce GTX 780 Ti xf86-nouveau: 1.0.12 I blacklisted nouveau module for full OS initialisation before reproducing, then issued: # modprobe nouveau debug=trace After that screen becomes black and in dmesg appears: BUG: unable to handle kernel NULL pointer dereference at 0000000000000210 Bug is not reproducible with 4.7-rc2 or earlier mainline.

**Patch (excerpt):**
```
diff --git a/drivers/gpu/drm/nouveau/nouveau_fbcon.c b/drivers/gpu/drm/nouveau/nouveau_fbcon.c index 300ea03..d1f248f 100644 --- a/drivers/gpu/drm/nouveau/nouveau_fbcon.c +++ b/drivers/gpu/drm/nouveau/nouveau_fbcon.c @@ -552,7 +552,8 @@ nouveau_fbcon_init(struct drm_device *dev) if (ret) goto fini; - fbcon->helper.fbdev->pixmap.buf_align = 4; + if (fbcon->helper.fbdev) + fbcon->helper.fbdev->pixmap.buf_align = 4; return 0; fini: -- 2.9.0 
```

---

## 3. Bug 101521 — iwlwifi: WARNING when setting Tx power with WEXT while in RFKILL - MWG100249491

- **Component:** network-wireless  |  **Kernel:** 4.1.2  |  **Reported:** 2015-07-14 20:35 UTC by Martin Mokrejs
- **Fixed file:** `net/mac80211/iface.c`  |  **Fixed fn:** ieee80211_recalc_txpower
- **Crash names files:** net/mac80211/driver-ops.h
- **URL:** n/a

**Description (excerpt):** Created attachment 182661 [details] lspci -vvvx I am testing vanilla linux-4.1.2 kernel on Dell Vostro 3550 laptop with A12 BIOS. During cold boot I received: [ 20.114785] r8169 0000:05:00.0: Direct firmware load for rtl_nic/rtl8168e-2.fw failed with error -2 [ 20.114795] r8169 0000:05:00.0 enp5s0: unable to load firmware patch rtl_nic/rtl8168e-2.fw (-2) [ 20.138835] r8169 0000:05:00.0 enp5s0: link down [ 20.493918] ------------[ cut here ]------------ [ 20.493928] WARNING: CPU: 2 PID: 3162 at net/mac80211/driver-ops.h:12 ieee80211_bss_info_change_notify+0x1e2/0x1f0() [ 20.493930] wlp9s0: Failed check-sdata-in-driver check, flags: 0x0 [ 20.493931] Modules linked in: fuse x86_pkg_temp_thermal

**Patch (excerpt):**
```
From ac99d0dac74970d97dbfc0a6d640162179b20795 Mon Sep 17 00:00:00 2001 From: Emmanuel Grumbach <emmanuel.grumbach@intel.com> Date: Mon, 2 Nov 2015 14:01:35 +0200 Subject: [PATCH] mac80211: ensure we don't update tx power on a non-running sdata We can't update the Tx power on the device unless it is running. type=bugfix bug=cq:MWG100249491 fixes=unknown Change-Id: I42a1a4785053f5d70b5174bb80aef3ac9e5231fb Signed-off-by: Emmanuel Grumbach <emmanuel.grumbach@intel.com> --- I think it fixes: commit db82d8a966ded064bd4cf0e1fcca13442f50d0ae Author: Lorenzo Bianconi <lorenzo.bianconi83@gmail.com> Date: Wed Jan 14 12:55:08 2015 +0100 mac80211: enable TPC through mac80211 stack But I am not sure --- 
```

---

## 4. Bug 90521 — Asus t100ta Buttons not working

- **Component:** Config-Interrupts  |  **Kernel:** 3.19-rc2  |  **Reported:** 2014-12-31 15:23 UTC by Brian Loften
- **Fixed file:** `drivers/gpio/gpio-crystalcove.c`  |  **Fixed fn:** crystalcove_gpio_irq_handler
- **Crash names files:** kernel/irq/handle.c, kernel/irq/manage.c
- **URL:** n/a

**Description (excerpt):** Hello the side buttons for volume on the Asust100 baytrail are not working properly they are being detected by the crystalcove-gpio 265: 0 0 0 0 Crystal Cove 5 gpio_crystalcove 266: 0 0 0 0 Crystal Cove 0 volume_up 267: 0 0 0 0 Crystal Cove 1 volume_down 273: 0 0 0 0 Crystal Cove 7 rotation_lock 274: 0 0 0 0 Crystal Cove 8 home 360: 17 0 however when i push the volune buttons i get the following error message 4089.639205] WARNING: CPU: 2 PID: 72 at kernel/irq/manage.c:661 irq_nested_primary_handler+0x2c/0x30() [ 4089.639216] Primary handler called for nested irq 267 [ 4089.639224] Modules linked in: hci_uart joydev snd_soc_sst_baytrail_pcm asus_nb_wmi gpio_keys asus_wmi hid_generic sparse_ke

**Patch (excerpt):**
```
From c4719c161bd3ed8dfcbac7562561739ec6968a3b Mon Sep 17 00:00:00 2001 From: Aaron Lu <aaron.lu@intel.com> Date: Fri, 9 Jan 2015 14:05:47 +0800 Subject: [PATCH] gpio: crystalcove: use handle_nested_irq The CrystalCove GPIO chip has can_sleep set so its demultiplexed irqs will have IRQ_NESTED_THREAD flag set, thus we should use the nested version handle_nested_irq in CrystalCove's irq handler instead of handle_generic_irq, or the following warning will be hit and the functionality is lost: [ 4089.639554] Hardware name: ASUSTeK COMPUTER INC. T100TA/T100TA, BIOS T100TA.313 08/13/2014 [ 4089.639564] 00000002 00000000 c24fbdf4 c16e0257 c24fbe38 c24fbe28 c105390c c18ec480 [ 4089.639596] c24fbe54 0
```

---

## 5. Bug 60583 — Kernel oops at boot in acpi_ev_notify_dispatch

- **Component:** ACPICA-Core  |  **Kernel:** 3.5.4  |  **Reported:** 2013-07-19 12:45 UTC by ronald.vink
- **Fixed file:** `drivers/acpi/acpica/evxface.c`  |  **Fixed fn:** acpi_remove_notify_handler, acpi_remove_gpe_handler
- **URL:** n/a

**Description (excerpt):** Created attachment 106942 [details] Output of acpidump, hwinfo lspci syslog Sometimes the kernel oops at boot, something to do with acpi. It started when I installed 3.5.4 on a Panasonic CF-19 Toughbook. I tried 3.10.1 but the same result. Crash occurs in same function but different adress. (drivers/acpi/acpica/evmisc.c line 267 for 3.5.4 and line 216 for 3.1.0.1) syslog reports : Jul 5 10:44:36 ship1 kernel: BUG: unable to handle kernel NULL pointer dereference at (null) Jul 5 10:44:36 ship1 kernel: IP: [< (null)>] (null) Jul 5 10:44:36 ship1 kernel: *pde = 00000000 Jul 5 10:44:36 ship1 kernel: Oops: 0010 [#1] SMP Jul 5 10:44:36 ship1 kernel: Modules linked in: af_packet uinput nfsd exportf

**Patch (excerpt):**
```
From d20ef436012704eb2d18f2c0d03ad770beec2572 Mon Sep 17 00:00:00 2001 From: Lv Zheng <lv.zheng@intel.com> Data: Thu, 12 Dec 2013 10:33:13 +0800 Subject: [DBG PATCH] ACPICA: Events: Add delayed handler flushing to ensure all executions are exit. According to the report, current Linux kernel code is facing a boot time race issue in the acpi_remove_notify_handler(). The notify handlers can be invoked after flushing that is implemented in acpi_os_wait_events_complete(). This patch moves the flushing code to the position after removing the notify handlers to fix this issue. This patch also cleans up all AcpiOsWaitEventsComplete() invocations. Buglink: https://bugzilla.kernel.org/show_bug.cgi?id=
```

---

## 6. Bug 50491 — rmmod/modprobe i7core_edac leads to kernel oops

- **Component:** EDAC  |  **Kernel:** 3.0.39  |  **Reported:** 2012-11-13 13:55 UTC by Jean Delvare
- **Fixed file:** `drivers/edac/i7core_edac.c`  |  **Fixed fn:** i7core_get_onedevice
- **Crash names files:** include/linux/kref.h
- **URL:** n/a

**Description (excerpt):** If I run the following on my system: # while rmmod i7core_edac ; do modprobe i7core_edac ; done I quickly get a flood of warning and error messages in the kernel logs. First I get 3 correct cycles: EDAC PCI: Removed device 0 for i7core_edac EDAC PCI controller: DEV 0000:ff:03.0 EDAC MC: Removed device 0 for i7core_edac.c i7 core #0: DEV 0000:ff:03.0 EDAC MC0: Giving out device to 'i7core_edac.c' 'i7 core #0': DEV 0000:ff:03.0 EDAC PCI1: Giving out device to module 'i7core_edac' controller 'EDAC PCI controller': DEV '0000:ff:03.0' (POLLED) EDAC i7core: Driver loaded, 1 memory controller(s) found. but then a first failure occurs: EDAC PCI: Removed device 3 for i7core_edac EDAC PCI controller: 

**Patch (excerpt):**
```
From: Jean Delvare <jdelvare@suse.de> Subject: i7core_edac: Fix PCI device reference count The reference count changes done by pci_get_device can be a little misleading when the usage diverges from the most common scheme. The reference count of the device passed as the last parameter is always decreased, even if the function returns no new device. So if we are going to try alternative device IDs, we must manually increment the device reference count before each retry. If we don't, we end up decreasing the reference count, and after a few modprobe/rmmod cycles the PCI devices will vanish. Signed-off-by: Jean Delvare <jdelvare@suse.de> Cc: Mauro Carvalho Chehab <mchehab@redhat.com> Cc: Alan Co
```

---

## 7. Bug 35472 — [bisected] [r600] radeondrmfb rendering is broken and running X makes GPU lock-up on RV770 CE (Radeon HD 4730)

- **Component:** Video  |  **Kernel:** 2.6.38  |  **Reported:** 2011-05-20 04:03 UTC by Sergey Kondakov
- **Fixed file:** `drivers/gpu/drm/radeon/rv770.c`  |  **Fixed fn:** rv770_program_channel_remap
- **Crash names files:** drivers/gpu/drm/radeon/radeon_fence.c
- **URL:** n/a

**Description (excerpt):** with 2.6.37 it's all OK but since 2.6.38 from very framebuffer initialization screen is filled with dense grey lines looking like ugly grid. also per every 3cm on my 1920x1080/23' screen there is a distinctive whitish vertical line. when X try to startup i can see cursor and can move it around for a while (that grey grid is there too) but kdm does not starting up and GPU locks up. it is the same with 2.6.39. here is `dmesg|grep drm` for 2.6.39: [ 0.462282] [drm] Initialized drm 1.1.0 20060810 [ 0.462315] [drm] radeon defaulting to kernel modesetting. [ 0.462337] [drm] radeon kernel modesetting enabled. [ 0.462575] [drm] initializing kernel modesetting (RV770 0x1002:0x944E). [ 0.462608] [drm]

**Patch (excerpt):**
```
From bc239235f154b113c93a506b716b00ce81c3f5b8 Mon Sep 17 00:00:00 2001 From: Alex Deucher <alexdeucher@gmail.com> Date: Wed, 29 Jun 2011 09:36:04 -0400 Subject: [PATCH] drm/radeon/kms: Fix chremap setup on RV770 CE CE variant requires a different chremap setup. Fixes: https://bugzilla.kernel.org/show_bug.cgi?id=35472 Signed-off-by: Alex Deucher <alexdeucher@gmail.com> Cc: stable@kernel.org --- drivers/gpu/drm/radeon/rv770.c | 6 ++++++ 1 files changed, 6 insertions(+), 0 deletions(-) diff --git a/drivers/gpu/drm/radeon/rv770.c b/drivers/gpu/drm/radeon/rv770.c index 6f508ff..8bb347d 100644 --- a/drivers/gpu/drm/radeon/rv770.c +++ b/drivers/gpu/drm/radeon/rv770.c @@ -575,6 +575,12 @@ static voi
```

---

## 8. Bug 33232 — WARNING: at /build/buildd/linux-2.6.38/net/wireless/scan.c:591 cfg80211_inform_bss_frame 0x1da/0x1f0 [cfg80211]()

- **Component:** Wireless  |  **Kernel:** 2.6.38  |  **Reported:** 2011-04-13 18:48 UTC by njin
- **Fixed file:** `drivers/net/wireless/zd1211rw/zd_mac.c`  |  **Fixed fn:** zd_mac_tx_status, zd_mac_rx
- **Crash names files:** build/buildd/linux-2.6.38/net/wireless/scan.c
- **URL:** https://bugs.launchpad.net/ubuntu/+so...

**Description (excerpt):** Hello Reported just to keep track, system seems to work. - latest updates installed - window with stop sign displayed on desktop every time after full loading re kernel developed a serious problem .... - os still functional in spite of above mssge (can perform updates, use mail, browse) ProblemType: KernelOops DistroRelease: Ubuntu 11.04 Package: linux-image-2.6.38-8-generic 2.6.38-8.42 [ 52.942507] WARNING: at /build/buildd/linux-2.6.38/net/wireless/scan.c:591 cfg80211_inform_bss_frame+0x1da/0x1f0 [cfg80211]() [ 52.942509] Hardware name: GA-MA78GM-S2HP [ 52.942510] Modules linked in: binfmt_misc nls_iso8859_1 nls_cp437 vfat fat snd_hda_codec_hdmi arc4 snd_hda_codec_realtek snd_usb_audio snd

**Patch (excerpt):**
```
zd1211rw: fix invalid signal values from device From: Jussi Kivilinna <jussi.kivilinna@mbnet.fi> Driver uses IEEE80211_HW_SIGNAL_UNSPEC and so signal values reported to mac80211 should be in range 0..100. Sometimes device return out of range values. This patch adds checks to enforce range returned from driver to mac80211 be in 0..100 range. Signed-off-by: Jussi Kivilinna <jussi.kivilinna@mbnet.fi> --- drivers/net/wireless/zd1211rw/zd_mac.c | 13 +++++++++++-- 1 files changed, 11 insertions(+), 2 deletions(-) diff --git a/drivers/net/wireless/zd1211rw/zd_mac.c b/drivers/net/wireless/zd1211rw/zd_mac.c index 5037c8b..ec7bcb0 100644 --- a/drivers/net/wireless/zd1211rw/zd_mac.c +++ b/drivers/net/w
```

---

## 9. Bug 32032 — Divide error in minstrel_ht_tx_status followed by hang

- **Component:** Staging  |  **Kernel:** 2.6.38  |  **Reported:** 2011-03-27 21:46 UTC by Wouter Cloetens
- **Fixed file:** `drivers/staging/brcm80211/sys/wlc_ampdu.c`  |  **Fixed fn:** wlc_ampdu_dotxstatus_complete
- **URL:** n/a

**Description (excerpt):** Created attachment 52232 [details] syslog capturing crashes Debian Squeeze with updated kernels containing brcm80211 driver. Reproduced with the following kernel packages: linux-image-2.6.37-trunk-686 2.6.37-1~experimental.1 linux-image-2.6.37.2-686 2.6.37-2 linux-image-2.6.38-1-686 2.6.38-1 with two different firmware versions for brcm80211, currently: firmware-brcm80211 0.29 The system worked reliably with the first kernel until an automated package update occurred. Wireless is now unusable. I have been unable to trace what may have changed to trigger the problem. After associating, the following crash occurs, followed by a second crash in acpi_idle_enter_bm, which then keeps occurring, re

**Patch (excerpt):**
```
diff -urp linux-2.6-2.6.38/drivers/staging//brcm80211/sys/wlc_ampdu.c linux-2.6-2.6.38-brcmfix/drivers/staging//brcm80211/sys/wlc_ampdu.c --- linux-2.6-2.6.38/drivers/staging//brcm80211/sys/wlc_ampdu.c 2011-03-15 02:20:32.000000000 +0100 +++ linux-2.6-2.6.38-brcmfix/drivers/staging//brcm80211/sys/wlc_ampdu.c 2011-04-08 21:17:05.886442876 +0200 @@ -1119,16 +1119,6 @@ wlc_ampdu_dotxstatus_complete(struct amp tx_info->flags |= IEEE80211_TX_STAT_ACK; tx_info->flags |= IEEE80211_TX_STAT_AMPDU; - /* XXX TODO: Make these accurate. */ - tx_info->status.ampdu_ack_len = - (txs-> - status & TX_STATUS_FRM_RTX_MASK) >> - TX_STATUS_FRM_RTX_SHIFT; - tx_info->status.ampdu_len = - (txs-> - status & TX_STATUS
```

---

## 10. Bug 31872 — boot panic unless acpi=off, Thread overran stack, or stack corrupted - Toshiba Satellite/mobile P4

- **Component:** ACPICA-Core  |  **Kernel:** 2.6.38  |  **Reported:** 2011-03-25 20:17 UTC by Pascal Dormeau
- **Fixed file:** `drivers/acpi/scan.c`  |  **Fixed fn:** acpi_bus_add_power_resource
- **URL:** n/a

**Description (excerpt):** Created attachment 51972 [details] lspci -vvv My laptop cannot boot anymore with latest 2.6.38 kernel (also confirmed with 2.6.38 rc6, rc7 and rc8) while ACPI support is enabled (booting with ACPI=off allows ending the boot sequence but many functionalities are lost). A kernel panic occurs early during the boot. Older kernels until 2.6.37.2 did not trigger this bug on that laptop. It's the official Debian kernel 2.6.38-1-686.

**Patch (excerpt):**
```
--- drivers/acpi/scan.c | 24 +++++++++++++++++------- 1 file changed, 17 insertions(+), 7 deletions(-) Index: linux-2.6/drivers/acpi/scan.c =================================================================== --- linux-2.6.orig/drivers/acpi/scan.c +++ linux-2.6/drivers/acpi/scan.c @@ -1322,16 +1322,26 @@ end: static void acpi_bus_add_power_resource(acpi_handle handle) { - struct acpi_bus_ops ops = { - .acpi_op_add = 1, - .acpi_op_start = 1, - }; + //struct acpi_bus_ops ops = { + // .acpi_op_add = 1, + // .acpi_op_start = 1, + //}; struct acpi_device *device = NULL; acpi_bus_get_device(handle, &device); - if (!device) - acpi_add_single_object(&device, handle, ACPI_BUS_TYPE_POWER, - ACPI_STA_DE
```

---

## 11. Bug 25692 — Kernel oops (NULL pointer deref) during boot on stac92xx_unsol_event

- **Component:** Sound  |  **Kernel:** 2.6.37-rc7  |  **Reported:** 2010-12-27 12:08 UTC by Nicos P.
- **Fixed file:** `sound/pci/hda/patch_sigmatel.c`  |  **Fixed fn:** stac_check_auto_mic
- **URL:** n/a

**Description (excerpt):** Created attachment 41702 [details] Full kernel log I am using linux-image-2.6.37-rc7-amd64 (2.6.37~rc7-1~experimental.1) from debian experimental. My motherboard is Intel D946GZIS. During boot I get this oops and sound does not work. It used to work on 2.6.36 and before. Below is the relevant part of dmesg. I also attached the whole thing (kernel.log). I am new to submitting kernel bugs so I apologise beforehand if I am missing any info. Please let me know if you need anything else. [ 6.267424] HDA Intel 0000:00:1b.0: PCI INT A -> GSI 22 (level, low) -> IRQ 22 [ 6.267479] HDA Intel 0000:00:1b.0: irq 40 for MSI/MSI-X [ 6.267505] HDA Intel 0000:00:1b.0: setting latency timer to 64 [ 6.320950] 

**Patch (excerpt):**
```
From 80c678526d7da73bde4d46a4622449c2b3c88409 Mon Sep 17 00:00:00 2001 From: Takashi Iwai <tiwai@suse.de> Date: Thu, 13 Jan 2011 08:08:08 +0100 Subject: [PATCH] ALSA: hda - Fix NULL-derefence with a single mic in STAC auto-mic detection When only one mic is available and it's an analog mic, the current IDT/STAC parser may give an Oops. Reference: bko#25692 https://bugzilla.kernel.org/show_bug.cgi?id=25692 Signed-off-by: Takashi Iwai <tiwai@suse.de> Cc: <stable@kernel.org> --- sound/pci/hda/patch_sigmatel.c | 2 +- 1 files changed, 1 insertions(+), 1 deletions(-) diff --git a/sound/pci/hda/patch_sigmatel.c b/sound/pci/hda/patch_sigmatel.c index c8d812e..4ab019d 100644 --- a/sound/pci/hda/patch
```

---

## 12. Bug 24312 — [i915] null pointer dereference on modprobe in intel_svdo_read_byte.clone.8

- **Component:** Video  |  **Kernel:** 2.6.37-rc3  |  **Reported:** 2010-12-05 01:55 UTC by Ben Gamari
- **Fixed file:** `drivers/gpu/drm/i915/intel_sdvo.c`  |  **Fixed fn:** intel_sdvo_select_i2c_bus
- **URL:** n/a

**Description (excerpt):** The i915 module in Natty's 2.6.37-rc3-7 (and perhaps others) kernel oopses with a null pointer dereference on boot on my i915GM-based Dell Latitude D610 as seen below, [ 16.693732] i915 0000:00:02.0: PCI INT A -> GSI 16 (level, low) -> IRQ 16 [ 16.693741] i915 0000:00:02.0: setting latency timer to 64 [ 16.753618] BUG: unable to handle kernel NULL pointer dereference at (null) [ 16.753753] IP: [<c04ca13e>] i2c_transfer+0x1e/0xc0 [ 16.753851] *pde = 3f032067 [ 16.753940] Oops: 0000 [#1] SMP [ 16.754060] last sysfs file: /sys/module/ssb/initstate [ 16.754124] Modules linked in: i915(+) b43(+) snd_seq_device mac80211 drm_kms_helper drm sunrpc cfg80211 yenta_socket dell_laptop pcmcia_rsrc snd dc

**Patch (excerpt):**
```
From d74e6cebf4c6f4e29c6ed345f868739028c36415 Mon Sep 17 00:00:00 2001 From: Chris Wilson <chris@chris-wilson.co.uk> Date: Wed, 8 Dec 2010 16:48:21 +0000 Subject: [PATCH] drm/i915/sdvo: Only use the SDVO pin if it is in the valid range BIOSes. Can't live without them (apparently), definitely can't live with them. Reported-by: Ben Gamari <bgamari@gmail.com> Bugzilla: https://bugzilla.kernel.org/show_bug.cgi?id=24312 Signed-off-by: Chris Wilson <chris@chris-wilson.co.uk> --- drivers/gpu/drm/i915/intel_sdvo.c | 9 ++++++--- 1 files changed, 6 insertions(+), 3 deletions(-) diff --git a/drivers/gpu/drm/i915/intel_sdvo.c b/drivers/gpu/drm/i915/intel_sdvo.c index d97e6cb..8b436d7 100644 --- a/driver
```

---

## 13. Bug 21092 — Kernel 2.6.36 Bug during quotaon on reiserfs

- **Component:** ReiserFS  |  **Kernel:** 2.6.36  |  **Reported:** 2010-10-24 16:57 UTC by markus.gapp
- **Fixed file:** `fs/reiserfs/super.c`  |  **Fixed fn:** reiserfs_quota_on
- **Crash names files:** fs/reiserfs/lock.c
- **URL:** n/a

**Description (excerpt):** I get this bug during boot at enabling usrquta for a reiser(3)fs since 2.6.36. The kernel is a x86_64 smp. The reiserfs reisdes on a dm raid level 5. The same setup worked with kernel version 2.6.35.7, of course there was no other configuratrion change between 2.6.35.7 and 2.6.36. REISERFS warning (device dm-4): reiserfs-2500 finish_unfinished: cannot turn on journaled quota: error -3 ------------[ cut here ]------------ kernel BUG at fs/reiserfs/lock.c:43! invalid opcode: 0000 [#1] SMP last sysfs file: /sys/devices/virtual/vc/vcsa12/uevent CPU 5 Modules linked in: snd_seq_dummy snd_seq_oss snd_seq_midi_event snd_seq snd_seq_device snd_pcm_oss snd_mixer_oss quota_v2 quota_tree snd_hda_codec_

**Patch (excerpt):**
```
From 5bad9463d118228deed9ba61f9ab759ff15fad52 Mon Sep 17 00:00:00 2001 From: Jan Kara <jack@suse.cz> Date: Wed, 27 Oct 2010 23:55:31 +0200 Subject: [PATCH] reiserfs: Fix locking in reiserfs_quota_on() reiserfs_quota_on() unpacks a tail of quota file in case it has one. But after BKL conversion, reiserfs_unpack() expects to be called with write_lock held. So acquire the lock before calling reiserfs_unpack() to avoid assertion failures. Signed-off-by: Jan Kara <jack@suse.cz> --- fs/reiserfs/super.c | 2 ++ 1 files changed, 2 insertions(+), 0 deletions(-) diff --git a/fs/reiserfs/super.c b/fs/reiserfs/super.c index 6e85cfd..73c000f 100644 --- a/fs/reiserfs/super.c +++ b/fs/reiserfs/super.c @@ -2
```

---

## 14. Bug 19462 — Reproducible Kernel panic/oops during boot and startup - Panasonic Toughbooks

- **Component:** ACPICA-Core  |  **Kernel:** 2.6.32  |  **Reported:** 2010-10-01 22:28 UTC by Anthony Awtrey
- **Fixed file:** `drivers/acpi/acpica/dswexec.c`  |  **Fixed fn:** acpi_ds_exec_begin_op
- **Crash names files:** kernel/cred.c, mm/slab.c
- **URL:** n/a

**Description (excerpt):** I've got reproducible kernel panics on recent stable kernels (2.6.32.8/16/23 and 2.6.35.2 specifically), but not on 2.6.30.x kernels. The panic/oops are occurring on two different hardware platforms; the Panasonic Toughbook CF-19 Mark 3 and and Toughbook CF-74 Mark 4. These are the latest revisions of these hardware models and we have seen the issue on multiple units. I'll attach the dmesg output from a few different panics / oops we've captured. There are two or three variations of kernel panics that repeat, so I'll include representatives from each type. All of the kernel panics I've seen occur during boot (initramfs or early init boot process). Once a system is up and running fully, I've 

**Patch (excerpt):**
```
Signed-off-by: Bob Moore <robert.moore@intel.com> --- diff --git a/drivers/acpi/acpica/dswexec.c b/drivers/acpi/acpica/dswexec.c index d555b37..6b0b5d0 100644 --- a/drivers/acpi/acpica/dswexec.c +++ b/drivers/acpi/acpica/dswexec.c @@ -300,10 +300,25 @@ acpi_ds_exec_begin_op(struct acpi_walk_state *walk_state, * we must enter this object into the namespace. The created * object is temporary and will be deleted upon completion of * the execution of this method. + * + * Note 10/2010: Except for the Scope() op. This opcode does + * not actually create a new object, it refers to an existing + * object. However, for Scope(), we want to indeed open a + * new scope. */ - status = acpi_ds_load2_begin
```

---

## 15. Bug 15908 — Not able to use nozomi modem

- **Component:** Other  |  **Kernel:** 2.6.34-rc6  |  **Reported:** 2010-05-05 12:32 UTC by Marek
- **Fixed file:** `drivers/char/nozomi.c`  |  **Fixed fn:** ntty_install
- **URL:** n/a

**Description (excerpt):** There is device in /dev/ directory: ls -l /dev/noz* crw-rw---- 1 root dialout 251, 0 2010-05-05 11:31 /dev/noz0 crw-rw---- 1 root dialout 251, 1 2010-05-05 11:31 /dev/noz1 crw-rw---- 1 root dialout 251, 2 2010-05-05 11:31 /dev/noz2 crw-rw---- 1 root dialout 251, 3 2010-05-05 11:31 /dev/noz3 but trying to use it from any probram (pppd, comgt) gives: Can't open device /dev/noz0 and the dmesg has: Warning: dev (noz0) tty->count(0) != #fd's(1) in tty_open noz: activated 0: f685b860 BUG: unable to handle kernel NULL pointer dereference at 000000bc IP: [<c046b03c>] mutex_lock+0xc/0x30 *pde = 00000000 Oops: 0002 [#1] SMP last sysfs file: /sys/devices/pci0000:00/0000:00:14.4/0000:02:06.0/net/mon.wla

**Patch (excerpt):**
```
--- drivers/char/nozomi.c | 1 + 1 file changed, 1 insertion(+) --- a/drivers/char/nozomi.c +++ b/drivers/char/nozomi.c @@ -1611,6 +1611,7 @@ static int ntty_install(struct tty_drive ret = tty_init_termios(tty); if (ret == 0) { tty_driver_kref_get(driver); + tty->count++; driver->ttys[tty->index] = tty; } return ret; 
```

---

## 16. Bug 15407 — All Lenovo i5/i7 notebooks do not resume properly after suspend - system resumes but will hang if resumed a second time

- **Component:** Power-Sleep-Wake  |  **Kernel:** 2.6.32  |  **Reported:** 2010-02-27 00:31 UTC by Bryn Hughes
- **Fixed file:** `drivers/acpi/sleep.c`  |  **Fixed fn:** acpisleep_dmi_table
- **URL:** n/a

**Description (excerpt):** After unloading drivers that cause problems with suspend (xhci, bluetooth, etc) the system can suspend OK. On resume however this message is displayed in dmesg: [18446744064.763411] irq 9: nobody cared (try booting with the "irqpoll" option) [18446744064.763419] Pid: 0, comm: swapper Tainted: G W 2.6.32-14-generic #20-Ubuntu [18446744064.763423] Call Trace: [18446744064.763426] <IRQ> [<ffffffff810c4c1b>] __report_bad_irq+0x2b/0xa0 [18446744064.763439] [<ffffffff810c4e1c>] note_interrupt+0x18c/0x1d0 [18446744064.763446] [<ffffffff81019f09>] ? read_tsc+0x9/0x20 [18446744064.763452] [<ffffffff810c551d>] handle_fasteoi_irq+0xdd/0x100 [18446744064.763457] [<ffffffff81015d52>] handle_irq+0x22/0x30

**Patch (excerpt):**
```
diff --git a/drivers/acpi/sleep.c b/drivers/acpi/sleep.c index f74834a..b770fc8 100644 --- a/drivers/acpi/sleep.c +++ b/drivers/acpi/sleep.c @@ -450,6 +450,38 @@ static struct dmi_system_id __initdata acpisleep_dmi_table[] = { }, }, { + .callback = init_set_sci_en_on_resume, + .ident = "Lenovo ThinkPad T410", + .matches = { + DMI_MATCH(DMI_SYS_VENDOR, "LENOVO"), + DMI_MATCH(DMI_PRODUCT_VERSION, "ThinkPad T410"), + }, + }, + { + .callback = init_set_sci_en_on_resume, + .ident = "Lenovo ThinkPad T510", + .matches = { + DMI_MATCH(DMI_SYS_VENDOR, "LENOVO"), + DMI_MATCH(DMI_PRODUCT_VERSION, "ThinkPad T510"), + }, + }, + { + .callback = init_set_sci_en_on_resume, + .ident = "Lenovo ThinkPad W510",
```

---

## 17. Bug 15366 — sysfs oops when reading current_clocksource if GENERIC_TIME=n

- **Component:** Other  |  **Kernel:** 2.6.32  |  **Reported:** 2010-02-21 20:19 UTC by Aaro Koskinen
- **Fixed file:** `kernel/time/clocksource.c`  |  **Fixed fn:** clocksource_done_booting
- **URL:** n/a

**Description (excerpt):** curr_clocksource is uninitialized if GENERIC_TIME=n # cat /sys/devices/system/clocksource/clocksource0/current_clocksource [ 187.940000] Unable to handle kernel NULL pointer dereference at virtual address 00000000 [ 187.960000] pgd = df160000 [ 187.960000] [00000000] *pgd=bf11a031, *pte=00000000, *ppte=00000000 [ 187.970000] Internal error: Oops: 17 [#1] PREEMPT [ 187.970000] last sysfs file: /sys/devices/system/clocksource/clocksource0/current_clocksource [ 187.970000] Modules linked in: [ 187.970000] CPU: 0 Not tainted (2.6.32.8-iop32x #13) [ 187.970000] PC is at sysfs_show_current_clocksources+0x2c/0x58 [ 187.970000] LR is at sysfs_show_current_clocksources+0x18/0x58 [ 187.970000] pc : [<

**Patch (excerpt):**
```
diff --git a/kernel/time/clocksource.c b/kernel/time/clocksource.c index e85c234..c436ee5 100644 --- a/kernel/time/clocksource.c +++ b/kernel/time/clocksource.c @@ -568,6 +568,10 @@ static inline void clocksource_select(void) { } */ static int __init clocksource_done_booting(void) { + mutex_lock(&clocksource_mutex); + curr_clocksource = clocksource_default_clock(); + mutex_unlock(&clocksource_mutex); + finished_booting = 1; /* 
```

---

## 18. Bug 14957 — Blank screen with KMS enabled

- **Component:** Other  |  **Kernel:** 2.6.33-rc2  |  **Reported:** 2009-12-30 00:08 UTC by Philipp Kohlbecher
- **Fixed file:** `drivers/gpu/drm/i915/intel_lvds.c`  |  **Fixed fn:** bad_lid_status
- **Crash names files:** drivers/gpu/drm/drm_crtc_helper.c
- **URL:** n/a

**Description (excerpt):** When the i915 module is loaded with modeset=1, the screen is blanked and stays that way, with the following in dmesg: [drm] DAC-6: set mode 640x480 0 [drm] TV-14: set mode NTSC 480i 0 ------------[ cut here ]------------ WARNING: at drivers/gpu/drm/drm_crtc_helper.c:1032 drm_helper_initial_config+0x36/0x52 [drm_kms_helper]() Hardware name: SX20S No connectors reported connected with modes Modules linked in: snd_seq_dummy snd_seq_oss snd_seq_midi_event snd_seq snd_seq_device snd_intel8x0(+) firewire_ohci snd_intel8x0m(+) pcmcia snd_pcm_oss snd_ac97_codec firewire_core ac97_bus snd_mixer_oss i915(+) joydev crc_itu_t yenta_socket snd_pcm drm_kms_helper snd_timer drm rsrc_nonstatic b44 ipw2200 s

**Patch (excerpt):**
```
From e4d034db2abdcafc1f137d959fca137ce67bee47 Mon Sep 17 00:00:00 2001 From: Zhao Yakui <yakui.zhao@intel.com> Date: Wed, 6 Jan 2010 21:14:35 +0800 Subject: [PATCH v2] drm/i915: Add HP nx9020/Samsung SX20S to ACPI LID quirk list The HP comaq nx9020/Samsung SX20S laptop always report that the LID status is closed and we can't use it reliabily for LVDS detection. So add the two boxes into the quirk list. http://bugzilla.kernel.org/show_bug.cgi?id=14957 http://bugzilla.kernel.org/show_bug.cgi?id=14554 Signed-off-by: Zhao Yakui <yakui.zhao@intel.com> Tested-by: Philipp Kohlbecher<xt28@gmx.de> --- V1->V2: Fix a typo error. Thank Philipp for pointing that incorrect DMI string is used for Samsung S
```

---

## 19. Bug 14686 — WARNING: at drivers/net/wireless/ath/ath5k/base.c:1142 ath5k_tasklet_rx+0x47a/0x5f0

- **Component:** network-wireless  |  **Kernel:** 2.6.32  |  **Reported:** 2009-11-25 04:59 UTC by Nicolas Stransky
- **Fixed file:** `drivers/net/wireless/ath/ath5k/eeprom.c`  |  **Fixed fn:** ath5k_eeprom_init_header
- **Crash names files:** drivers/net/wireless/ath/ath5k/base.c
- **URL:** n/a

**Description (excerpt):** Created attachment 23926 [details] boot dmesg Hi, Since 2.6.32-rc8 I observe the following in my dmesg: WARNING: at drivers/net/wireless/ath/ath5k/base.c:1142 ath5k_tasklet_rx+0x47a/0x5f0 [ath5k]() Hardware name: 2007WS4 invalid hw_rix: 1b Modules linked in: vboxnetadp vboxnetflt vboxdrv usb_storage tun sco bridge stp llc bnep acpi_cpufreq cpufreq_powersave binfmt_misc uinput fuse hdaps tp_smapi thinkpad_ec cpufreq_stats cpufreq_ondemand freq_table loop dm_mod btusb snd_hda_codec_analog snd_hda_intel snd_hda_codec snd_pcm_oss snd_mixer_oss snd_pcm snd_seq_midi uhci_hcd snd_rawmidi snd_seq_midi_event snd_seq pcmcia snd_timer snd_seq_device ath5k snd psmouse ehci_hcd ath yenta_socket soundcore

**Patch (excerpt):**
```
diff --git a/drivers/net/wireless/ath/ath5k/eeprom.c b/drivers/net/wireless/ath/ath5k/eeprom.c index 644962a..7918852 100644 --- a/drivers/net/wireless/ath/ath5k/eeprom.c +++ b/drivers/net/wireless/ath/ath5k/eeprom.c @@ -97,6 +97,7 @@ ath5k_eeprom_init_header(struct ath5k_hw *ah) struct ath5k_eeprom_info *ee = &ah->ah_capabilities.cap_eeprom; int ret; u16 val; + u32 cksum, offset; /* * Read values from EEPROM and store them in the capability structure @@ -111,7 +112,6 @@ ath5k_eeprom_init_header(struct ath5k_hw *ah) if (ah->ah_ee_version < AR5K_EEPROM_VERSION_3_0) return 0; -#ifdef notyet /* * Validate the checksum of the EEPROM date. There are some * devices with invalid EEPROMs. @@ -124,7 
```

---

## 20. Bug 14143 — OOPS when setting nr_requests for md devices

- **Component:** Block Layer  |  **Kernel:** 2.6.31  |  **Reported:** 2009-09-08 08:48 UTC by aCaB
- **Fixed file:** `block/blk-sysfs.c`  |  **Fixed fn:** queue_requests_store
- **URL:** n/a

**Description (excerpt):** Hi, Echoing any value to /sys/block/mdX/queue/nr_requests causes the kernel to OOPS and often to panic within 5-20 seconds. Doing the same for the underlaying block device works fine. Reproduces easily on all the boxes I've tried. Example bt: [ 6336.680154] BUG: unable to handle kernel NULL pointer dereference at (null) [ 6336.680159] IP: [<ffffffff8102c8fc>] __wake_up_common+0x26/0x72 [ 6336.680167] PGD 8d450067 PUD 8c91e067 PMD 0 [ 6336.680171] Oops: 0000 [#1] PREEMPT SMP [ 6336.680174] last sysfs file: /sys/devices/virtual/block/md3/queue/nr_requests [ 6336.680177] CPU 1 [ 6336.680179] Modules linked in: xt_tcpudp nf_conntrack_ipv4 nf_defrag_ipv4 xt_state nf_conntrack iptable_filter ip_ta

**Patch (excerpt):**
```
diff --git a/block/blk-sysfs.c b/block/blk-sysfs.c index d3aa2aa..b78c9c3 100644 --- a/block/blk-sysfs.c +++ b/block/blk-sysfs.c @@ -40,7 +40,12 @@ queue_requests_store(struct request_queue *q, const char *page, size_t count) { struct request_list *rl = &q->rq; unsigned long nr; - int ret = queue_var_store(&nr, page, count); + int ret; + + if (!q->request_fn) + return -EINVAL; + + ret = queue_var_store(&nr, page, count); if (nr < BLKDEV_MIN_RQ) nr = BLKDEV_MIN_RQ; 
```

---

## 21. Bug 207835 — ACPI video backlight brightness control does not work on Acer TravelMate 5735Z by default

- **Component:** Other  |  **Kernel:** 5.6.7  |  **Reported:** 2020-05-21 21:01 UTC by Paul Menzel
- **Fixed file:** `drivers/acpi/video_detect.c`  |  **Fixed fn:** video_detect_dmi_table
- **URL:** n/a

**Description (excerpt):** On the Intel GM45/GMA 4500MHD laptop with Debian Sid/unstable and Linux 5.6.7 and GNOME Shell 3.36.2, trying to change the brightness of the internal display using the function keys, GNOME shows the OSD, which seems to have five levels (from acer_wmi?), but the actual brightness does *not* change. There is only `/sys/class/backlight/intel_backlight/brightness` though, and writing values to it seems to work. Booting the system with `acpi_backlight=vendor`, exposes `/sys/devices/platform/acer-wmi/backlight/acer-wmi/brightness`, but the behavior is the same. Booting the system with `acpi_backlight=native` or `acpi_backlight=native`, changing the brightness with the function keys works, and ther

**Patch (excerpt):**
```
From c55ae691503c56f502d36ab7649ee77d820e3d25 Mon Sep 17 00:00:00 2001 From: Paul Menzel <pmenzel@molgen.mpg.de> Date: Thu, 21 May 2020 23:15:24 +0200 Subject: [PATCH] ACPI: video: Use native backlight on Acer TravelMate 5735Z MIME-Version: 1.0 Content-Type: text/plain; charset=UTF-8 Content-Transfer-Encoding: 8bit Currently, changing the brightness of the internal display of the Acer TravelMate 5735Z does not work. Pressing the function keys or changing the slider, GNOME Shell 3.36.2 displays the OSD (five steps), but the brightness does not change. The Acer TravelMate 5735Z shipped with Windows 7 and as such does not trigger our "win8 ready" heuristic for preferring the native backlight in
```

---

## 22. Bug 206661 — iwlwifi:9260: missing PCI subdevice entries for 0x2526 (0x04010, 0x4018 and 0x401C)

- **Component:** network-wireless  |  **Kernel:** 5.6-rc2  |  **Reported:** 2020-02-25 02:22 UTC by Mark Bidewell
- **Fixed file:** `drivers/net/wireless/intel/iwlwifi/pcie/drv.c`  |  **Fixed fn:** iwl_dev_info_table
- **URL:** n/a

**Description (excerpt):** Created attachment 287603 [details] Boot Log of Error I am using Kernel 5.6 RC2 and I am seeing issues where firmware is not being loaded for my Intel Corporation Wireless-AC 9260 card. Attached is the boot logging. If I can do anything to debug, let me know,

**Patch (excerpt):**
```
From f842f4ad6098dd99c22886554dc93947818d4d2a Mon Sep 17 00:00:00 2001 From: Luca Coelho <luciano.coelho@intel.com> Date: Tue, 10 Mar 2020 14:25:21 +0200 Subject: [PATCH] iwlwifi: pcie: add 0x2526/0x401* devices back to cfg detection Three devices, with PCI device ID 0x2526 and subdevice IDs 0x4010, 0x4018 and 0x401C were removed accidentally. Add them back. Reported-by: Brett Hassal <brett.hassal@gmail.com> Bugzilla: https://bugzilla.kernel.org/show_bug.cgi?id=206661 Fixes: 0b295a1eb81f ("iwlwifi: add device name to device_info") Signed-off-by: Luca Coelho <luciano.coelho@intel.com> --- drivers/net/wireless/intel/iwlwifi/pcie/drv.c | 3 +++ 1 file changed, 3 insertions(+) diff --git a/driver
```

---

## 23. Bug 203475 — Samsung 860 EVO queued TRIM issues

- **Component:** Serial ATA  |  **Kernel:** 4.14.114  |  **Reported:** 2019-05-01 22:00 UTC by Roman Mamedov
- **Fixed file:** `drivers/ata/libata-core.c`  |  **Fixed fn:** ata_device_blacklist
- **URL:** n/a

**Description (excerpt):** Created attachment 282579 [details] dmesg of the errors occuring I have a Samsung SSD 860 EVO mSATA 500GB SSD connected via an ASMedia ASM1062 Serial ATA Controller. It causes has 20-30 seconds lockups on fstrim (which runs during bootup on my system), with messages such as: [ 332.792044] ata14.00: exception Emask 0x0 SAct 0x3fffe SErr 0x0 action 0x6 frozen [ 332.798271] ata14.00: failed command: SEND FPDMA QUEUED [ 332.804499] ata14.00: cmd 64/01:08:00:00:00/00:00:00:00:00/a0 tag 1 ncq dma 512 out res 40/00:00:00:00:00/00:00:00:00:00/00 Emask 0x4 (timeout) [ 332.817145] ata14.00: status: { DRDY } After disabling queued TRIM via the included patch, the issue disappears.

**Patch (excerpt):**
```
$ diff -u a/drivers/ata/libata-core.c b/drivers/ata/libata-core.c --- a/drivers/ata/libata-core.c 2019-05-01 13:55:02.646011817 +0500 +++ b/drivers/ata/libata-core.c 2019-05-01 13:55:57.290012703 +0500 @@ -4563,6 +4563,8 @@ ATA_HORKAGE_ZERO_AFTER_TRIM, }, { "Samsung SSD 850*", NULL, ATA_HORKAGE_NO_NCQ_TRIM | ATA_HORKAGE_ZERO_AFTER_TRIM, }, + { "Samsung SSD 860*", NULL, ATA_HORKAGE_NO_NCQ_TRIM | + ATA_HORKAGE_ZERO_AFTER_TRIM, }, { "FCCT*M500*", NULL, ATA_HORKAGE_NO_NCQ_TRIM | ATA_HORKAGE_ZERO_AFTER_TRIM, }, 
```

---

## 24. Bug 203369 — A4Tech mouse: horizontal scrolling is recognized as vertical since kernel 5.0

- **Component:** Input Devices  |  **Kernel:** 5.0  |  **Reported:** 2019-04-21 11:24 UTC by Igor Kushnir
- **Fixed file:** `drivers/hid/hid-a4tech.c`  |  **Fixed fn:** a4_input_mapped, a4_event
- **URL:** n/a

**Description (excerpt):** I have an A4Tech WOP-49Z mouse, which has two wheels - one for vertical and one for horizontal scrolling. It has worked perfectly well with many Linux kernel versions since 2011. With the latest stable kernel version 5.0, however, the horizontal wheel acts as an inverted vertical wheel. xev reports both vertical and horizontal wheel scrolling as buttons 4/5 with kernel versions 5.0.5, 5.0.7. With kernel versions 4.19.32, 4.19.34 and 4.20.17, xev reports vertical wheel scrolling as buttons 4/5 and horizontal wheel scrolling as buttons 6/7. I'm testing different kernel versions in the same system with the same other package versions. I'm rebooting and switching between different installed kern

**Patch (excerpt):**
```
diff --git a/drivers/hid/hid-a4tech.c b/drivers/hid/hid-a4tech.c index 9428ea7cdf8a..fafb9fa558e7 100644 --- a/drivers/hid/hid-a4tech.c +++ b/drivers/hid/hid-a4tech.c @@ -38,7 +38,7 @@ static int a4_input_mapped(struct hid_device *hdev, struct hid_input *hi, { struct a4tech_sc *a4 = hid_get_drvdata(hdev); - if (usage->type == EV_REL && usage->code == REL_WHEEL) + if (usage->type == EV_REL && usage->code == REL_WHEEL_HI_RES) set_bit(REL_HWHEEL, *bit); if ((a4->quirks & A4_2WHEEL_MOUSE_HACK_7) && usage->hid == 0x00090007) @@ -60,7 +60,7 @@ static int a4_event(struct hid_device *hdev, struct hid_field *field, input = field->hidinput->input; if (a4->quirks & A4_2WHEEL_MOUSE_HACK_B8) { - if (usag
```

---

## 25. Bug 200989 — ACPI / LPSS Braswell Lenovo 11e won't boot as of LPSS commit in 4.17.12 (with patch)

- **Component:** Power-Other  |  **Kernel:** 4.17.12  |  **Reported:** 2018-09-01 07:45 UTC by William Lieurance
- **Fixed file:** `drivers/acpi/acpi_lpss.c`  |  **Fixed fn:** acpi_lpss_dismiss
- **URL:** n/a

**Description (excerpt):** Created attachment 278225 [details] [PATCH] ACPI / LPSS: Ensure LPIOEP is always set on resume Hi there. I've got a 3rd generation Lenovo 11e that locks up on boot. The processor inside is an Intel N3150, which is family 6, model 0x4c, which is one that turns on lpss_quirks. I was able to bisect the problem commit to the merge of 12864ff8545f6b8144fdf1bb89b5663357f29ec4 which skipped over some IOSF updates when exiting D3 that wasn't matched by a call to the handler for entering D3. What I've been able to see is that on boot, the acpi_lpss_resume() function gets called, but the acpi_lpss_suspend() hasn't. Because of this, the IOSF write to LPSS_IOSF_UNIT_LPIOEP never happens, and for some re

**Patch (excerpt):**
```
From 27fda1ab0d800966b0ec1c444fe356812bd2f04e Mon Sep 17 00:00:00 2001 From: Zhang Rui <rui.zhang@intel.com> Date: Mon, 3 Sep 2018 10:00:07 +0800 Subject: [PATCH] ACPI / LPSS: Force lpss quirks on boot Commit 12864ff8545f ("ACPI / LPSS: Avoid PM quirks on suspend and resume from hibernation") bypasses lpss quirks for S3 and S4, by setting a flag for S3/S4 in acpi_lpss_suspend(), and check that flag in acpi_lpss_resume(). But this overlooks the boot case where acpi_lpss_resume() may get called without a corresponding acpi_lpss_suspend() having been called. Thus force setting the flag during boot. Fixes: 12864ff8545f (ACPI / LPSS: Avoid PM quirks on suspend and resume from hibernation) Link: h
```

---

## 26. Bug 195869 — Wireless ioctls fail if struct iwreq is at the end of a memory mapping

- **Component:** Wireless  |  **Kernel:** 4.12-rc1  |  **Reported:** 2017-05-24 02:21 UTC by Robert O'Callahan
- **Fixed file:** `net/core/dev_ioctl.c`  |  **Fixed fn:** dev_ioctl
- **URL:** n/a

**Description (excerpt):** Created attachment 256697 [details] complete reduced testcase If you do, say struct iwreq* req = ...; int ret = ioctl(sockfd, SIOCGIWNAME, req); the ioctl will fail with EFAULT if req points to valid memory that is exactly sizeof(struct iwreq). Full testcase attached. The problem is that dev_ioctl() does a copy_from_user(sizeof(struct ifreq)). On x86-64 that's 40 bytes, but sizeof(struct iwreq) is only 32 bytes. This isn't a huge deal, but it does mean that user code that stores struct iwreq on the heap can randomly fail once in a blue moon, and that's bad. Alternatively it could be documented somewhere that user code should actually pass in a struct ifreq and cast it to struct iwreq for all

**Patch (excerpt):**
```
From cae58779548126d5c537197bfda068c835a9e0b1 Mon Sep 17 00:00:00 2001 From: Johannes Berg <johannes.berg@intel.com> Date: Wed, 14 Jun 2017 09:28:11 +0200 Subject: [PATCH] dev_ioctl: copy only the smaller struct iwreq for wext Unfortunately, struct iwreq isn't a proper subset of struct ifreq, but is still handled by the same code path. Robert reported that then applications may (randomly) fault if the struct iwreq they pass happens to land within 8 bytes of the end of a mapping (the struct is only 32 bytes, vs. struct ifreq's 40 bytes). To fix this, pull out the code handling wireless extension ioctls and copy only the smaller structure in this case. This bug goes back a long time, I tracked
```

---

## 27. Bug 195651 — Boot EC - Asus BIOS contain broken DSDT EC but working ECDT EC

- **Component:** EC  |  **Kernel:** 4.11  |  **Reported:** 2017-05-04 05:02 UTC by Lv Zheng
- **Fixed file:** `drivers/acpi/ec.c`  |  **Fixed fn:** ec_parse_device
- **URL:** n/a

**Description (excerpt):** Created attachment 256185 [details] acpidump output The Asus laptops X550VXK/FX502VD/FX502VE have a BIOS bug where the ECDT (correctly) states that EC events trigger GPE 0x23, but the DSDT _GPE method (incorrectly) says GPE 0x33. A cursory glance of the code suggests that this should work regardless (because it looks like Linux would treat the ECDT and DSDT as two separate ECs supported simultaneously), but in practice it is not working since the ECDT is ultimately ignored in favour of the DSDT EC. The sequence of events is: 1. acpi_ec_ecdt_probe() is called in early boot, and calls acpi_config_boot_ec(is_ecdt=true) for the ECDT EC. acpi_config_boot_ec() sets boot_ec to this new EC, and boot

**Patch (excerpt):**
```
From: Lv Zheng <lv.zheng@intel.com> Subject: [PATCH] ACPI / EC: Enhace boot EC sanity check It's reported that some buggy BIOS tables can contain 2 DSDT ECs and some of them is invalid. As we shouldn't evaluate _STA here, this patch enhances sanity checks as a workaround to skip the wrong EC. Link: https://bugzilla.kernel.org/show_bug.cgi?id=195651 Reported-by: Daniel Drake <drake@endlessm.com> Signed-off-by: Lv Zheng <lv.zheng@intel.com> --- drivers/acpi/ec.c | 62 ++++++++++++++++++++++++------------------------- drivers/acpi/internal.h | 4 ++-- 2 files changed, 32 insertions(+), 34 deletions(-) Index: linux-acpica/drivers/acpi/ec.c ==========================================================
```

---

## 28. Bug 187061 — Poweroff and reboot hungs the PC with screen off and leds blinking on Latitude E7250

- **Component:** Power-Off  |  **Kernel:** 4.9-rc4  |  **Reported:** 2016-11-06 10:55 UTC by Gianpaolo
- **Fixed file:** `drivers/acpi/sleep.c`  |  **Fixed fn:** acpi_sleep_tts_switch, acpi_sleep_init
- **URL:** n/a

**Description (excerpt):** Created attachment 243731 [details] Screenshot just before hanging When doing a poweroff or a reboot the PC stops for a few seconds, apparently at the very end of the process, then it hungs. Screen is blank but leds (disk, power and wifi) blink. I compile the vanilla kernel myself (and the attached files refers to my kernel) but the same problem affects all the kernels I tested, including the original 4.8.0 deloivered with debian SID, and kernel 4.8 delivered with Ubuntu 16.10. I am attaching a screenshot of the console during the seconds of waiting just before the screen goes blank and the leds start blinking. I am also attaching dmesg result with the last running kernel (4.7.10) and with t

**Patch (excerpt):**
```
diff --git a/drivers/acpi/sleep.c b/drivers/acpi/sleep.c index 2b38c1b..7a2e4d4 100644 --- a/drivers/acpi/sleep.c +++ b/drivers/acpi/sleep.c @@ -47,32 +47,15 @@ static void acpi_sleep_tts_switch(u32 acpi_state) } } -static void acpi_sleep_pts_switch(u32 acpi_state) -{ - acpi_status status; - - status = acpi_execute_simple_method(NULL, "\\_PTS", acpi_state); - if (ACPI_FAILURE(status) && status != AE_NOT_FOUND) { - /* - * OS can't evaluate the _PTS object correctly. Some warning - * message will be printed. But it won't break anything. - */ - printk(KERN_NOTICE "Failure in evaluating _PTS object\n"); - } -} - -static int sleep_notify_reboot(struct notifier_block *this, +static int tts_notify_
```

---

## 29. Bug 177311 — crazy interrupt rate on i801_smbus

- **Component:** Hardware Monitoring  |  **Kernel:** 4.8.1  |  **Reported:** 2016-10-12 20:59 UTC by Conrad Kostecki
- **Fixed file:** `drivers/i2c/busses/i2c-i801.c`  |  **Fixed fn:** i801_isr
- **URL:** n/a

**Description (excerpt):** I've noticed, when I do enable CONFIG_SENSORS_JC42 as a module or build into my kernel, this causes a very high rate of interrupts on i801_smbus - about 6000-8000 per second according to /proc/interrupts. After 20 minutes, there were about 5 million interrupts generated on i801_smbus. When I do unload the module jc42, the interrupts do not stop, until I do a complete reboot. Mainboard: Supermicro A1SRM-2758F Kernel: Gentoo-Sources 4.8.1 (Happens also with Vanilla 4.8.1 and older kernel versions) dmesg: [ 8.319900] i801_smbus 0000:00:1f.3: enabling device (0140 -> 0143) [ 8.321864] i801_smbus 0000:00:1f.3: SMBus using PCI interrupt [ 8.326098] ismt_smbus 0000:00:13.0: enabling device (0140 ->

**Patch (excerpt):**
```
diff --git a/drivers/i2c/busses/i2c-i801.c b/drivers/i2c/busses/i2c-i801.c index 89ae78ef1a1c..f6e124b8392e 100644 --- a/drivers/i2c/busses/i2c-i801.c +++ b/drivers/i2c/busses/i2c-i801.c @@ -625,6 +625,8 @@ static irqreturn_t i801_isr(int irq, void *dev_id) /* Confirm this is our interrupt */ pci_read_config_word(priv->pci_dev, PCI_STATUS, &pcists); + dev_dbg_ratelimited(&priv->pci_dev->dev, "pcicst %#x, SMBHSTSTS %#x\n", + pcists, inb_p(SMBHSTSTS(priv))); if (!(pcists & PCI_STATUS_INTERRUPT)) return IRQ_NONE; 
```

---

## 30. Bug 117651 — Root NFS and autofs - mount disappears due to inode revalidate failed

- **Component:** NFS  |  **Kernel:** 4.1.15  |  **Reported:** 2016-05-05 11:21 UTC by alexpro
- **Fixed file:** `net/sunrpc/xprtsock.c`  |  **Fixed fn:** xs_sock_set_reuseport
- **URL:** n/a

**Description (excerpt):** Created attachment 215321 [details] log fragment with failed getattr After upgrading from 3.14.12 to 4.1.15 I've got strange behaviour with autofs. It happens on diskless machine with root on NFS. There is autofs indirect mount on /storage, where NFS volumes are mounted on demand. Everything mounts normally, but after mount expiration (during unmount) autofs mount disappears - that is, not only /storage/<volume> unmounts, but /storage is also unmounted. This happens quite often - usually on the very first expiration. automount logs umount error in such cases. Without autofs, mount/umount of the same NFS volume works correctly. With NFS debug enabled, I've got following errors: NFS reply geta

**Patch (excerpt):**
```
From 8129c6bfdc7e588a90a7d6942fd34c43c6a4f8b8 Mon Sep 17 00:00:00 2001 From: Nicholas Krause <xerofoify@gmail.com> Date: Sun, 31 Jul 2016 16:45:33 -0400 Subject: [PATCH] sunrpc Signed-off-by: Nicholas Krause <xerofoify@gmail.com> --- net/sunrpc/xprtsock.c | 6 +++--- 1 file changed, 3 insertions(+), 3 deletions(-) diff --git a/net/sunrpc/xprtsock.c b/net/sunrpc/xprtsock.c index 111767a..1bf3014 100644 --- a/net/sunrpc/xprtsock.c +++ b/net/sunrpc/xprtsock.c @@ -1743,11 +1743,11 @@ static unsigned short xs_get_random_port(void) * Note that this function has to be called on all sockets that share the * same port, and it must be called before binding. */ -static void xs_sock_set_reuseport(struct 
```
