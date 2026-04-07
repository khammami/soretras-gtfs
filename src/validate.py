import argparse
import subprocess
import sys
from pathlib import Path

from .config import OUTPUT_DIR, REPORTS_DIR


def validate(validator_path, gtfs_path=None):
    if gtfs_path is None:
        gtfs_path = OUTPUT_DIR / "soretras-gtfs.zip"

    if not Path(gtfs_path).exists():
        print(f"Error: GTFS file not found: {gtfs_path}")
        print("Run 'python -m src.main' first to generate the feed.")
        sys.exit(1)

    validator = Path(validator_path)
    if not validator.exists():
        print(f"Error: Validator not found: {validator}")
        print("Download from: https://github.com/MobilityData/gtfs-validator/releases")
        sys.exit(1)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    output_dir = REPORTS_DIR / "validation"
    output_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        "java", "-jar", str(validator),
        "-i", str(gtfs_path),
        "-o", str(output_dir),
    ]

    print(f"Running GTFS validator...")
    print(f"  Input: {gtfs_path}")
    print(f"  Output: {output_dir}")
    print(f"  Command: {' '.join(cmd)}")
    print()

    result = subprocess.run(cmd, capture_output=False)

    if result.returncode == 0:
        print(f"\nValidation complete. Check results in {output_dir}")
    else:
        print(f"\nValidation finished with return code {result.returncode}")
        print(f"Check results in {output_dir}")

    return result.returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate SORETRAS GTFS feed")
    parser.add_argument(
        "--validator-path",
        required=True,
        help="Path to the MobilityData GTFS validator JAR file",
    )
    parser.add_argument(
        "--gtfs-path",
        default=None,
        help="Path to the GTFS zip file (default: output/soretras-gtfs.zip)",
    )
    args = parser.parse_args()
    sys.exit(validate(args.validator_path, args.gtfs_path))
