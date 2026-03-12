#!/usr/bin/env python3
"""
Contrast ratio checker for GUI style tokens
Computes WCAG-like contrast ratios for text/background pairs
"""
import json
import re
import argparse
from pathlib import Path


def hex_to_rgb(hex_color):
    """Convert hex color to RGB tuple"""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def relative_luminance(rgb):
    """Calculate relative luminance for WCAG contrast"""
    r, g, b = [x / 255.0 for x in rgb]
    
    def adjust(c):
        if c <= 0.03928:
            return c / 12.92
        else:
            return ((c + 0.055) / 1.055) ** 2.4
    
    r, g, b = adjust(r), adjust(g), adjust(b)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(color1, color2):
    """Calculate WCAG contrast ratio between two colors"""
    lum1 = relative_luminance(hex_to_rgb(color1))
    lum2 = relative_luminance(hex_to_rgb(color2))
    
    lighter = max(lum1, lum2)
    darker = min(lum1, lum2)
    
    return (lighter + 0.05) / (darker + 0.05)


def parse_style_tokens(style_file_path):
    """Parse color tokens from styles.py COLORS dictionary"""
    content = Path(style_file_path).read_text()
    
    # Extract COLORS dictionary
    colors_match = re.search(r'COLORS\s*=\s*\{([^}]+)\}', content, re.MULTILINE | re.DOTALL)
    if not colors_match:
        raise ValueError("COLORS dictionary not found in style file")
    
    colors_str = colors_match.group(1)
    tokens = {}
    
    # Parse each token: "key": "value"
    for match in re.finditer(r'"([^"]+)":\s*"([^"]+)"', colors_str):
        key, value = match.groups()
        tokens[key] = value
    
    return tokens


def check_pairs(tokens, pairs, threshold=4.5):
    """Check contrast ratios for specified text/background pairs"""
    results = []
    
    for pair in pairs:
        text_token = pair['text']
        bg_token = pair['background']
        
        if text_token not in tokens or bg_token not in tokens:
            results.append({
                'pair': f"{text_token} on {bg_token}",
                'text_color': None,
                'bg_color': None,
                'ratio': None,
                'pass': False,
                'error': 'Token not found'
            })
            continue
        
        text_color = tokens[text_token]
        bg_color = tokens[bg_token]
        ratio = contrast_ratio(text_color, bg_color)
        
        results.append({
            'pair': f"{text_token} on {bg_token}",
            'text_color': text_color,
            'bg_color': bg_color,
            'ratio': round(ratio, 2),
            'pass': ratio >= threshold,
            'threshold': threshold
        })
    
    return results


def main():
    parser = argparse.ArgumentParser(description='Check contrast ratios for GUI style tokens')
    parser.add_argument('--style-file', required=True, help='Path to styles.py')
    parser.add_argument('--pairs-file', help='JSON file with text/background pairs to check')
    parser.add_argument('--output', required=True, help='Output JSON file path')
    parser.add_argument('--threshold', type=float, default=4.5, help='WCAG contrast threshold')
    parser.add_argument('--only-failures', action='store_true', help='Only output failing pairs')
    
    args = parser.parse_args()
    
    # Parse tokens
    tokens = parse_style_tokens(args.style_file)
    
    # Load pairs
    if args.pairs_file:
        with open(args.pairs_file) as f:
            pairs_data = json.load(f)
            pairs = pairs_data.get('pairs', [])
    else:
        # Default critical pairs (using only tokens that exist in src/gui/styles.py)
        pairs = [
            {'text': 'text_secondary', 'background': 'bg_dark'},
            {'text': 'text_muted', 'background': 'bg_dark'},
            {'text': 'text_secondary', 'background': 'bg_card'},
            {'text': 'text_muted', 'background': 'bg_card'},
        ]
    
    # Check ratios
    results = check_pairs(tokens, pairs, threshold=args.threshold)
    
    # Filter if only failures requested
    if args.only_failures:
        results = [r for r in results if not r['pass']]
    
    # Output
    output_data = {
        'threshold': args.threshold,
        'results': results,
        'summary': {
            'total': len(results) if not args.only_failures else len(check_pairs(tokens, pairs, threshold=args.threshold)),
            'passed': sum(1 for r in results if r.get('pass')),
            'failed': sum(1 for r in results if not r.get('pass'))
        }
    }
    
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        json.dump(output_data, f, indent=2)
    
    print(f"✓ Contrast check complete: {output_data['summary']['passed']} passed, {output_data['summary']['failed']} failed")
    print(f"  Results: {output_path}")
    
    # Exit with error if any failures
    if output_data['summary']['failed'] > 0 and not args.only_failures:
        sys.exit(1)


if __name__ == "__main__":
    import sys
    main()
