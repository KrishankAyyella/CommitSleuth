"""
Structured feature extraction from Linux kernel bug reports.

Extracts three categories of high-precision signals:
  1. Component field → kernel path prefix mapping
  2. Call Trace function names → file matches
  3. Paths / CONFIG_ options / error codes mentioned in description

These operate without any ML — pure regex + lookup.
"""

import re
from typing import Optional

# ── Component → kernel path prefix mapping ────────────────────────────────
# Built from BugZilla component names in LinuxFLBench.
# Each entry maps a BugZilla Component string → list of path prefixes
# that should get a score boost.
COMPONENT_TO_PATHS = {
    # Networking
    "Network":              ["drivers/net/", "net/"],
    "network-wireless":     ["drivers/net/wireless/", "net/wireless/"],
    "Wireless":             ["drivers/net/wireless/", "net/wireless/"],
    "IEEE1394":             ["drivers/firewire/", "drivers/ieee1394/"],
    "NFS":                  ["fs/nfs/", "fs/nfsd/"],
    "Bluetooth":            ["drivers/bluetooth/", "net/bluetooth/"],

    # Storage
    "Serial ATA":           ["drivers/ata/"],
    "SCSI":                 ["drivers/scsi/"],
    "NVMe":                 ["drivers/nvme/"],
    "Block":                ["block/", "drivers/block/"],
    "Filesystems":          ["fs/"],
    "ext4":                 ["fs/ext4/"],
    "btrfs":                ["fs/btrfs/"],
    "XFS":                  ["fs/xfs/"],

    # Power management
    "Power-Battery":        ["drivers/acpi/", "drivers/power/"],
    "Power-Video":          ["drivers/acpi/", "drivers/gpu/"],
    "Power-Sleep-Wake":     ["drivers/acpi/", "kernel/power/"],
    "Power-Other":          ["drivers/acpi/", "drivers/cpufreq/"],
    "Hibernation/Suspend":  ["kernel/power/", "drivers/acpi/"],
    "cpufreq":              ["drivers/cpufreq/"],
    "EC":                   ["drivers/acpi/"],
    "ACPICA-Core":          ["drivers/acpi/"],
    "Platform":             ["drivers/platform/"],

    # Graphics / display
    "Video":                ["drivers/gpu/drm/", "drivers/video/"],
    "DRM":                  ["drivers/gpu/drm/"],
    "fbdev":                ["drivers/video/fbdev/"],

    # Input / HID
    "Input Devices":        ["drivers/input/", "drivers/hid/"],
    "HID":                  ["drivers/hid/"],
    "Touchpad":             ["drivers/input/"],
    "Keyboard":             ["drivers/input/keyboard/"],

    # Audio
    "Sound":                ["sound/", "drivers/sound/"],

    # USB
    "USB":                  ["drivers/usb/"],

    # Memory / MM
    "Memory Management":    ["mm/"],
    "Huge Pages":           ["mm/"],

    # Scheduler / core
    "Scheduler":            ["kernel/sched/"],
    "IRQ":                  ["kernel/irq/", "arch/"],
    "Locking":              ["kernel/locking/"],

    # Architecture-specific
    "x86":                  ["arch/x86/"],
    "ARM":                  ["arch/arm/", "arch/arm64/"],

    # Virtualization
    "KVM":                  ["arch/x86/kvm/", "virt/kvm/"],
    "Xen":                  ["drivers/xen/", "arch/x86/xen/"],

    # Security
    "SELinux":              ["security/selinux/"],
    "Crypto":               ["crypto/"],

    # Hardware monitoring
    "Hardware Monitoring":  ["drivers/hwmon/"],

    # Misc
    "Other":                [],   # no path boost
}

def get_component_paths(component: str) -> list:
    """Return kernel path prefixes for a BugZilla Component string."""
    if not component:
        return []
    # Exact match first
    if component in COMPONENT_TO_PATHS:
        return COMPONENT_TO_PATHS[component]
    # Fuzzy match: check if any key is a substring
    cl = component.lower()
    for key, paths in COMPONENT_TO_PATHS.items():
        if key.lower() in cl or cl in key.lower():
            return paths
    return []


# ── Call Trace parser ──────────────────────────────────────────────────────
# Matches lines like:
#   iwl_trans_pcie_send_hcmd+0x166/0x500 [iwlwifi]
#   ? enqueue_task_fair+0xb6/0x6d0
#   <IRQ>
_TRACE_FUNC_RE = re.compile(
    r'^\s*\??\s*([a-zA-Z_][a-zA-Z0-9_]{2,})\+0x[0-9a-f]+/0x[0-9a-f]+',
    re.MULTILINE
)
_CALL_TRACE_BLOCK_RE = re.compile(
    r'Call Trace:(.+?)(?:\n\n|\Z)',
    re.DOTALL | re.IGNORECASE
)

def extract_call_trace_functions(text: str) -> list:
    """
    Extract function names from a Linux kernel Call Trace in bug description.
    Returns list of function names (stripped of module suffix like [iwlwifi]).
    """
    funcs = []
    for block_match in _CALL_TRACE_BLOCK_RE.finditer(text):
        block = block_match.group(1)
        for m in _TRACE_FUNC_RE.finditer(block):
            fn = m.group(1)
            # Skip generic scheduler/interrupt helpers
            if fn not in {'ret_from_fork', 'do_syscall_64', 'entry_SYSCALL_64',
                          'schedule', 'kthread', 'process_one_work'}:
                funcs.append(fn)
    return list(dict.fromkeys(funcs))  # deduplicate preserving order


# ── Driver paths mentioned in description ─────────────────────────────────
_PATH_RE = re.compile(r'\b(drivers/[\w/]+\.(?:c|h))\b')
_CONFIG_RE = re.compile(r'\b(CONFIG_[A-Z0-9_]+)\b')

def extract_mentioned_paths(text: str) -> list:
    return list(dict.fromkeys(_PATH_RE.findall(text)))

def extract_config_options(text: str) -> list:
    return list(dict.fromkeys(_CONFIG_RE.findall(text)))


# ── Kernel error markers ───────────────────────────────────────────────────
_ERROR_PATTERNS = [
    r'BUG:',
    r'WARNING:',
    r'WARN_ON',
    r'NULL pointer dereference',
    r'general protection fault',
    r'kernel BUG at',
    r'OOPS:',
    r'use-after-free',
    r'out-of-bounds',
    r'divide error',
    r'kernel panic',
]
_ERROR_RE = re.compile('|'.join(_ERROR_PATTERNS), re.IGNORECASE)

def extract_error_type(text: str) -> Optional[str]:
    m = _ERROR_RE.search(text)
    return m.group(0) if m else None


# ── Main feature extraction ────────────────────────────────────────────────
def extract_features(bug: dict) -> dict:
    """
    Extract all structured features from a bug report dict.

    Returns:
        component_paths:  list of kernel path prefixes from Component field
        call_trace_funcs: list of function names from Call Trace (if any)
        mentioned_paths:  explicit file paths in description
        config_options:   CONFIG_* mentions
        error_type:       first error keyword found (or None)
        has_call_trace:   bool
    """
    desc      = bug.get('description', '')
    component = bug.get('Component', '')

    call_funcs = extract_call_trace_functions(desc)

    return {
        'component_paths':  get_component_paths(component),
        'call_trace_funcs': call_funcs,
        'mentioned_paths':  extract_mentioned_paths(desc),
        'config_options':   extract_config_options(desc),
        'error_type':       extract_error_type(desc),
        'has_call_trace':   len(call_funcs) > 0,
    }


# ── Scoring helpers ────────────────────────────────────────────────────────
def component_match_score(filepath: str, component_paths: list) -> float:
    """1.0 if file matches any component path prefix, else 0.0"""
    for prefix in component_paths:
        if filepath.startswith(prefix):
            return 1.0
    return 0.0


def call_trace_match_score(filepath: str, file_content: str,
                            call_funcs: list) -> float:
    """
    Score = number of call trace functions found in this file's content,
    normalized by total call trace functions.
    Call trace is very high precision: even 1 match is strong signal.
    """
    if not call_funcs or not file_content:
        return 0.0
    matches = sum(1 for fn in call_funcs if fn in file_content)
    return matches / len(call_funcs)


def mentioned_path_score(filepath: str, mentioned_paths: list) -> float:
    """1.0 if this file is explicitly mentioned in the description."""
    for p in mentioned_paths:
        if filepath.endswith(p) or p.endswith(filepath):
            return 1.0
    return 0.0


if __name__ == '__main__':
    import json
    with open('data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl') as f:
        bugs = [json.loads(l) for l in f]

    # Stats
    n_call = sum(1 for b in bugs if extract_call_trace_functions(b['description']))
    n_comp = sum(1 for b in bugs if get_component_paths(b.get('Component', '')))
    n_path = sum(1 for b in bugs if extract_mentioned_paths(b['description']))

    print(f'Bugs with Call Trace functions: {n_call}/250')
    print(f'Bugs with Component path match: {n_comp}/250')
    print(f'Bugs with mentioned paths:      {n_path}/250')

    # Show a few examples
    for b in bugs:
        feats = extract_features(b)
        if feats['has_call_trace']:
            truth = b['paths'][0]
            print(f'\nBug {b["id"]}: {b["title"][:60]}')
            print(f'  Truth: {truth}')
            print(f'  Component: {b.get("Component")} → {feats["component_paths"]}')
            print(f'  Call funcs: {feats["call_trace_funcs"][:5]}')
            break
