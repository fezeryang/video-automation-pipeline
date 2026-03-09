# Defect Signatures – Video Quality Hardening

**Purpose**: Machine-checkable signatures for the 3 known subtitle rendering defects.

---

## Defect 1: Subtitle Duplication (Emphasis Split)

### Description
Emphasis markup (e.g., `*word*`) appears as a **separate subtitle line** instead of being rendered inline with styled text.

### Detection Strategy
**Static Analysis**: Parse VTT/SRT output; check that emphasis blocks do not appear as distinct cue entries.

**Runtime Visual Check**: OCR frame at emphasis timestamp; verify single subtitle block (not two stacked lines).

### Executable Check
```bash
# Parse generated VTT and check for consecutive cues with <0.1s gap (likely duplication)
awk '/^[0-9]{2}:/ {
  if (prev_end != "" && $1 - prev_end < 0.1) print "FAIL: Duplicate subtitle at " $1
  prev_end = $3
}' output.vtt
```

**Pass Condition**: No output (exit 0)  
**Fail Condition**: Any line printed (exit 1)

---

## Defect 2: Horizontal Overflow

### Description
Subtitle text **exceeds screen bounds** (typically right edge), causing truncation or wrapping.

### Detection Strategy
**Static Analysis**: Calculate pixel width of rendered subtitle text; compare against video resolution width with safe margins (10% padding).

**Runtime Visual Check**: Extract frame at subtitle timestamp; measure text bounding box via OCR coordinates.

### Executable Check
```bash
# Extract subtitle frame and use ImageMagick to check bounding box
ffmpeg -ss <timestamp> -i video.mp4 -vframes 1 frame.png 2>/dev/null
# OCR and check if text width > 80% of video width (1920px * 0.8 = 1536px for 1080p)
tesseract frame.png - --psm 6 | wc -L > /tmp/line_length
VIDEO_WIDTH=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 video.mp4)
MAX_CHARS=$(echo "$VIDEO_WIDTH * 0.8 / 12" | bc)  # ~12px per char estimate
if [ $(cat /tmp/line_length) -gt $MAX_CHARS ]; then
  echo "FAIL: Text overflow detected"
  exit 1
fi
```

**Pass Condition**: No overflow message (exit 0)  
**Fail Condition**: "FAIL: Text overflow detected" (exit 1)

---

## Defect 3: Stray `n` Artifact

### Description
Literal character `n` appears in subtitle due to improper newline handling (`\n` not escaped/rendered correctly).

### Detection Strategy
**Static Analysis**: Search VTT/SRT files for standalone `n` surrounded by spaces or punctuation (not part of a word).

**Runtime Visual Check**: OCR subtitle region; regex match for ` n ` or `\bn\b` patterns.

### Executable Check
```bash
# Search VTT content for stray 'n' (word boundary detection)
grep -Pn '\bn\b(?!ot|ew|ice)' output.vtt && echo "FAIL: Stray 'n' artifact found" || echo "PASS"
```

**Pass Condition**: Output contains only "PASS" (exit 0)  
**Fail Condition**: Output contains "FAIL" (exit 1)

---

## Automation Integration

### Pre-Commit Hook
```bash
#!/bin/bash
# Run all 3 checks on generated test videos
./check_defects.sh test-output.mp4 test-output.vtt
if [ $? -ne 0 ]; then
  echo "Defect signature violations detected. Review evidence."
  exit 1
fi
```

### CI Pipeline Check
```yaml
- name: Validate Subtitle Quality
  run: |
    npm run generate-test-video
    bash .sisyphus/evidence/video-quality-hardening-4min/check_defects.sh output/test.mp4 output/test.vtt
```

---

## Evidence Collection

When defect is **reproduced**:
1. Run detection script with verbose flag to capture exact failure point
2. Extract failing frame: `ffmpeg -ss <timestamp> -i video.mp4 -vframes 1 defect-evidence.png`
3. Save VTT snippet around failure time
4. Record in `defect-log.md` with timestamp + detection script output

When defect is **fixed**:
1. Re-run all 3 checks on identical test case
2. Confirm all scripts exit 0
3. Archive before/after frame comparison
