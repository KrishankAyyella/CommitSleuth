import json
import re
from collections import defaultdict

with open("data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl") as f:
    bugs = [json.loads(line) for line in f]

def extract_subsystem_from_path(path):
    """Extract top-level subsystem from file path.
    drivers/acpi/video_detect.c -> acpi
    drivers/net/wireless/intel/iwlwifi/pcie/drv.c -> net
    drivers/gpu/drm/i915/i915_drv.c -> gpu
    """
    parts = path.split('/')
    if len(parts) >= 2 and parts[0] == 'drivers':
        return parts[1]
    elif len(parts) >= 1:
        return parts[0]
    return 'unknown'

def extract_subsystem_from_patch(patch_text):
    """Extract subsystem from patch subject line.
    'ACPI: video: Use native backlight' -> 'acpi/video'
    'iwlwifi: pcie: add devices' -> 'net/wireless'
    """
    match = re.search(r'Subject: \[PATCH\] (.+)', patch_text)
    if match:
        subject = match.group(1)
        # Extract prefix like "ACPI: video:" or "iwlwifi: pcie:"
        prefix_match = re.match(r'^([\w/]+):\s*([\w/]+)?:', subject)
        if prefix_match:
            return prefix_match.group(1).lower()
    return None

def extract_keywords_from_patch(patch_text):
    """Extract meaningful keywords from patch diff."""
    keywords = set()
    
    # Get added/removed lines
    for line in patch_text.split('\n'):
        if line.startswith('+') or line.startswith('-'):
            # Extract function calls and identifiers
            tokens = re.findall(r'[a-z][a-z0-9_]{3,}', line.lower())
            keywords.update(tokens)
    
    # Remove common C keywords
    stopwords = {'return', 'void', 'else', 'this', 'that', 'with', 
                 'from', 'have', 'been', 'will', 'static', 'struct',
                 'const', 'unsigned', 'include', 'define', 'ifdef'}
    keywords -= stopwords
    return list(keywords)[:20]

# Build patch signature database
patch_db = []
subsystem_counts = defaultdict(int)

for bug in bugs:
    path = bug['paths'][0]
    subsystem = extract_subsystem_from_path(path)
    
    patch_text = bug['patch'][0] if bug['patch'] else ''
    patch_subsystem = extract_subsystem_from_patch(patch_text)
    keywords = extract_keywords_from_patch(patch_text)
    
    entry = {
        'id': bug['id'],
        'title': bug['title'],
        'path': path,
        'subsystem': subsystem,
        'patch_subsystem': patch_subsystem,
        'methods': bug['methods'],
        'keywords': keywords
    }
    patch_db.append(entry)
    subsystem_counts[subsystem] += 1

# Show subsystem distribution
print("=== Subsystem Distribution ===")
for subsystem, count in sorted(subsystem_counts.items(), 
                                key=lambda x: x[1], reverse=True)[:15]:
    print(f"{subsystem}: {count} bugs")

print(f"\nTotal unique subsystems: {len(subsystem_counts)}")
print(f"\nSample entry:")
print(json.dumps(patch_db[0], indent=2))

# Save patch database
with open('data/patch_db.json', 'w') as f:
    json.dump(patch_db, f, indent=2)
print("\nSaved patch_db.json")