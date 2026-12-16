import csv
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from parts.models import Vehicle


class Command(BaseCommand):
    help = "Safely update Dumara catalogue data from CSV files."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show proposed changes without modifying the database.",
        )

        parser.add_argument(
            "--update-year-ranges",
            action="store_true",
            help="Update Vehicle.year_range values from fitment.csv.",
        )

    # =========================================================
    # MAIN
    # =========================================================

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        update_year_ranges = options["update_year_ranges"]

        if not update_year_ranges:
            self.stdout.write("")
            self.stdout.write(
                self.style.WARNING(
                    "No update operation was specified."
                )
            )
            self.stdout.write("")
            self.stdout.write(
                "Available operation:"
            )
            self.stdout.write(
                "  --update-year-ranges"
            )
            self.stdout.write("")
            self.stdout.write(
                "Example:"
            )
            self.stdout.write(
                "  python manage.py update_catalog "
                "--update-year-ranges --dry-run"
            )
            return

        project_root = Path(__file__).resolve().parents[3]
        csv_path = project_root / "data" / "fitment.csv"

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "=============================================="
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                "          DUMARA CATALOG UPDATE"
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                "=============================================="
            )
        )
        self.stdout.write("")

        self.stdout.write(
            f"CSV file: {csv_path}"
        )

        if not csv_path.exists():
            self.stdout.write("")
            self.stdout.write(
                self.style.ERROR(
                    f"ERROR: File not found:\n{csv_path}"
                )
            )
            return

        if update_year_ranges:
            changes = self.analyze_year_ranges(csv_path)

            if changes is None:
                return

            self.display_year_range_changes(changes)

            if dry_run:
                self.stdout.write("")
                self.stdout.write(
                    self.style.SUCCESS(
                        "DRY RUN COMPLETE — "
                        "NO DATABASE CHANGES WERE MADE."
                    )
                )
                self.stdout.write("")
                return

            self.apply_year_range_changes(changes)

    # =========================================================
    # CSV
    # =========================================================

    def read_fitment_csv(self, csv_path):
        encodings = [
            "utf-8-sig",
            "utf-8",
            "cp1252",
            "latin1",
        ]

        required_headers = {
            "part_number",
            "make",
            "model",
            "year_range",
            "capacity",
            "engine",
            "model_type",
        }

        for encoding in encodings:
            try:
                with open(
                    csv_path,
                    "r",
                    encoding=encoding,
                    newline="",
                ) as csv_file:

                    reader = csv.DictReader(csv_file)

                    if not reader.fieldnames:
                        self.stdout.write(
                            self.style.ERROR(
                                "ERROR: CSV has no header row."
                            )
                        )
                        return None

                    headers = {
                        header.strip()
                        for header in reader.fieldnames
                        if header
                    }

                    missing = required_headers - headers

                    if missing:
                        self.stdout.write(
                            self.style.ERROR(
                                "ERROR: CSV is missing columns:"
                            )
                        )

                        for field in sorted(missing):
                            self.stdout.write(
                                f"  - {field}"
                            )

                        return None

                    return list(reader)

            except UnicodeDecodeError:
                continue

            except Exception as exc:
                self.stdout.write(
                    self.style.ERROR(
                        f"ERROR reading CSV: {exc}"
                    )
                )
                return None

        self.stdout.write(
            self.style.ERROR(
                "ERROR: Could not decode fitment.csv."
            )
        )

        return None

    # =========================================================
    # NORMALIZATION
    # =========================================================

    @staticmethod
    def clean(value):
        if value is None:
            return ""

        return " ".join(value.strip().split())

    @classmethod
    def normalize_part_number(cls, value):
        return cls.clean(value).upper()

    @classmethod
    def normalize_make(cls, value):
        return cls.clean(value).upper()

    @classmethod
    def normalize_year_range(cls, value):
        value = cls.clean(value)

        # Convert the current source format:
        #
        #     07.10?13.9
        #
        # into:
        #
        #     07.10 - 13.9
        #
        value = value.replace("?", " - ")

        # Clean up spacing around the separator.
        value = value.replace("  -  ", " - ")
        value = value.replace(" -  ", " - ")
        value = value.replace("  - ", " - ")

        return value

    # =========================================================
    # ANALYZE YEAR RANGES
    # =========================================================

    def analyze_year_ranges(self, csv_path):
        rows = self.read_fitment_csv(csv_path)

        if rows is None:
            return None

        changes = []

        # Prevent processing the same vehicle repeatedly when
        # several fitment rows belong to the same vehicle.
        seen = set()

        for row_number, row in enumerate(rows, start=2):

            part_number = self.normalize_part_number(
                row.get("part_number")
            )

            make = self.normalize_make(
                row.get("make")
            )

            model = self.clean(
                row.get("model")
            )

            original_year_range = self.clean(
                row.get("year_range")
            )

            normalized_year_range = (
                self.normalize_year_range(
                    original_year_range
                )
            )

            engine = self.clean(
                row.get("engine")
            )

            if not make or not model or not original_year_range:
                continue

            if original_year_range == normalized_year_range:
                continue

            vehicle_key = (
                make,
                model,
                original_year_range,
                engine,
            )

            if vehicle_key in seen:
                continue

            seen.add(vehicle_key)

            changes.append(
                {
                    "row": row_number,
                    "part_number": part_number,
                    "make": make,
                    "model": model,
                    "old_year_range": original_year_range,
                    "new_year_range": normalized_year_range,
                    "engine": engine,
                }
            )

        return changes

    # =========================================================
    # DISPLAY
    # =========================================================

    def display_year_range_changes(self, changes):
        self.stdout.write("")

        self.stdout.write(
            self.style.SUCCESS(
                f"Year-range changes found: {len(changes)}"
            )
        )

        self.stdout.write("")

        if not changes:
            self.stdout.write(
                self.style.SUCCESS(
                    "No year-range changes are required."
                )
            )
            return

        self.stdout.write(
            self.style.WARNING(
                "PROPOSED CHANGES:"
            )
        )

        self.stdout.write("")

        for change in changes[:100]:
            self.stdout.write(
                f"  {change['make']} "
                f"{change['model']} "
                f"[{change['engine']}]"
            )

            self.stdout.write(
                f"    {change['old_year_range']}"
                f"  ->  "
                f"{change['new_year_range']}"
            )

        if len(changes) > 100:
            self.stdout.write("")
            self.stdout.write(
                f"... and {len(changes) - 100} more."
            )

        self.stdout.write("")

    # =========================================================
    # APPLY YEAR RANGE CHANGES
    # =========================================================

    @transaction.atomic
    def apply_year_range_changes(self, changes):

        updated = 0
        not_found = 0
        ambiguous = 0

        for change in changes:

            vehicles = Vehicle.objects.filter(
                make=change["make"],
                model=change["model"],
                year_range=change["old_year_range"],
                engine=change["engine"],
            )

            count = vehicles.count()

            if count == 0:
                not_found += 1

                self.stdout.write(
                    self.style.WARNING(
                        "NOT FOUND: "
                        f"{change['make']} "
                        f"{change['model']} "
                        f"{change['old_year_range']} "
                        f"[{change['engine']}]"
                    )
                )

                continue

            if count > 1:
                ambiguous += 1

                self.stdout.write(
                    self.style.WARNING(
                        "AMBIGUOUS: "
                        f"{change['make']} "
                        f"{change['model']} "
                        f"{change['old_year_range']} "
                        f"[{change['engine']}] "
                        f"({count} records)"
                    )
                )

                continue

            vehicle = vehicles.first()

            vehicle.year_range = change[
                "new_year_range"
            ]

            vehicle.save(
                update_fields=["year_range"]
            )

            updated += 1

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "=============================================="
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                "          CATALOG UPDATE COMPLETE"
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                "=============================================="
            )
        )
        self.stdout.write("")

        self.stdout.write(
            self.style.SUCCESS(
                f"Vehicles updated : {updated}"
            )
        )

        self.stdout.write(
            f"Not found        : {not_found}"
        )

        self.stdout.write(
            f"Ambiguous        : {ambiguous}"
        )

        self.stdout.write("")

        self.stdout.write(
            self.style.SUCCESS(
                "Fitments themselves were NOT deleted or recreated."
            )
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Parts, prices, quantities and images were NOT modified."
            )
        )

        self.stdout.write("")
