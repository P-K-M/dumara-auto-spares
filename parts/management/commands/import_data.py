import csv
import os
from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from parts.models import (
    Part,
    Category,
    Brand,
    Vehicle,
    Fitment,
    OENumber,
    Specification,
)


# ============================================================
# IMAGE FALLBACKS
# ============================================================

FALLBACK_IMAGES = {
    ("ASIMCO", "BRAKE PADS"): "asimco_brake_pads (2).png",
    ("ASIMCO", "BRAKE SHOES"): "asimco_brake_shoes.png",
    ("NGK", "SPARK PLUGS"): "NGK_spark_plugs (2).png",
    ("DENSO", "SPARK PLUGS"): "denso_spark_plugs.png",
}}


# ============================================================
# MANAGEMENT COMMAND
# ============================================================

class Command(BaseCommand):

    help = (
        "Import inventory data from CSV files. "
        "Handles legitimate blank manufacturer fields, "
        "duplicate part numbers, fitments, OE numbers, "
        "and specifications."
    )

    # ========================================================
    # BASIC CLEANING
    # ========================================================

    def clean_str(self, value):
        """
        Convert a CSV value to a clean string.

        None and whitespace-only values become "".
        """

        if value is None:
            return ""

        return str(value).strip()

    def normalize_key(self, value):
        """
        Normalize a value for comparisons/lookups.
        """

        return self.clean_str(value).upper()

    def normalize_part_number(self, value):
        """
        Normalize part numbers.

        IMPORTANT:
        B7ES and BP7ES remain separate part numbers.
        """

        return self.clean_str(value).upper()

    def is_blank_row(self, row):
        """
        Return True when every field in a CSV row is blank.
        """

        if not row:
            return True

        for value in row.values():

            if self.clean_str(value):
                return False

        return True

    # ========================================================
    # NUMERIC CLEANING
    # ========================================================

    def clean_decimal(
        self,
        value,
        default=Decimal("0.00"),
    ):
        """
        Safely convert a value to Decimal.

        Blank price = 0.00
        Invalid price = 0.00
        """

        value = self.clean_str(value)

        if not value:
            return default

        value = value.replace(",", "")
        value = value.replace("KSh", "")
        value = value.replace("KES", "")
        value = value.strip()

        try:
            return Decimal(value)

        except (InvalidOperation, ValueError):
            return default

    def clean_int(
        self,
        value,
        default=0,
    ):
        """
        Safely convert a value to integer.

        Blank quantity = 0
        Invalid quantity = 0
        """

        value = self.clean_str(value)

        if not value:
            return default

        try:
            return int(float(value))

        except (ValueError, TypeError):
            return default

    # ========================================================
    # PROJECT PATHS
    # ========================================================

    def get_project_root(self):
        """
        import_data.py is located at:

            project_root/
                parts/
                    management/
                        commands/
                            import_data.py

        Therefore we move up four levels.
        """

        return os.path.dirname(
            os.path.dirname(
                os.path.dirname(
                    os.path.dirname(
                        os.path.abspath(__file__)
                    )
                )
            )
        )

    def get_data_directory(self):
        """
        Project data directory:

            project_root/data/
        """

        return os.path.join(
            self.get_project_root(),
            "data",
        )

    def get_media_parts_directory(self):
        """
        Project inventory image directory:

            project_root/media/parts/
        """

        return os.path.join(
            self.get_project_root(),
            "media",
            "parts",
        )

    def find_csv(self, *filenames):
        """
        Return the first existing CSV file.
        """

        data_dir = self.get_data_directory()

        for filename in filenames:

            path = os.path.join(
                data_dir,
                filename,
            )

            if os.path.exists(path):
                return path

        return None

    # ========================================================
    # CSV READING
    # ========================================================

    def read_csv_safe(self, path):
        """
        Read a CSV using Python's built-in csv module.

        No Pandas.
        No NumPy.

        Blank rows are retained here so that the importer
        can report them accurately.
        """

        encodings = [
            "utf-8-sig",
            "utf-8",
            "cp1252",
            "latin1",
        ]

        last_error = None

        for encoding in encodings:

            try:

                with open(
                    path,
                    "r",
                    encoding=encoding,
                    newline="",
                ) as file:

                    reader = csv.DictReader(file)

                    if not reader.fieldnames:

                        raise CommandError(
                            f"CSV file has no header row:\n{path}"
                        )

                    rows = []

                    for row in reader:

                        cleaned_row = {}

                        for key, value in row.items():

                            if key is None:
                                continue

                            clean_key = self.clean_str(key)

                            cleaned_row[clean_key] = (
                                self.clean_str(value)
                            )

                        rows.append(
                            cleaned_row
                        )

                    return rows

            except UnicodeDecodeError as exc:

                last_error = exc
                continue

        raise CommandError(
            f"Unable to read CSV file:\n"
            f"{path}\n\n"
            f"Last encoding error: {last_error}"
        )

    # ========================================================
    # COLUMN VALIDATION
    # ========================================================

    def validate_columns(
        self,
        rows,
        required_columns,
        filename,
    ):
        """
        Validate CSV headers.

        The presence of blank DATA is not considered a
        header error.
        """

        if not rows:
            return

        actual_columns = set(
            rows[0].keys()
        )

        missing = [
            column
            for column in required_columns
            if column not in actual_columns
        ]

        if missing:

            raise CommandError(
                f"\nMissing required columns in "
                f"{filename}:\n"
                f"  {', '.join(missing)}\n\n"
                f"Found columns:\n"
                f"  {', '.join(sorted(actual_columns))}"
            )

    # ========================================================
    # CONDITION
    # ========================================================

    def normalize_condition(self, value):
        """
        Normalize condition values.

        Blank condition defaults to new.
        """

        value = self.normalize_key(value)

        if value in {
            "USED",
            "SECOND HAND",
            "SECOND-HAND",
        }:
            return "used"

        if value in {
            "REFURBISHED",
            "RECONDITIONED",
            "RECON",
        }:
            return "refurbished"

        return "new"

    # ========================================================
    # PART ROW NORMALIZATION
    # ========================================================

    def normalize_part_row(self, row):
        """
        Normalize a parts.csv row.

        Returns None when part_number is blank.

        This allows manufacturer rows without a part number
        to be skipped safely.
        """

        part_number = self.normalize_part_number(
            row.get("part_number")
        )

        if not part_number:
            return None

        main_category = self.clean_str(
            row.get("main_category")
        )

        category = self.clean_str(
            row.get("category")
        )

        brand = self.clean_str(
            row.get("brand")
        )

        name = self.clean_str(
            row.get("name")
        )

        price = self.clean_decimal(
            row.get("price")
        )

        quantity = self.clean_int(
            row.get("quantity")
        )

        condition = self.normalize_condition(
            row.get("condition")
        )

        return {
            "part_number": part_number,
            "main_category": main_category,
            "category": category,
            "brand": brand,
            "name": name,
            "price": price,
            "quantity": quantity,
            "condition": condition,
        }

    # ========================================================
    # DUPLICATE PART MERGING
    # ========================================================

    def merge_part_rows(
        self,
        existing,
        new_row,
        row_number,
        part_number,
    ):
        """
        Merge duplicate part rows.

        Duplicate part numbers are expected because a single
        part can fit many vehicles.

        Blank textual values do not create conflicts.

        Non-blank conflicting inventory information does.
        """

        conflicts = []

        fields_to_compare = [
            "main_category",
            "category",
            "brand",
            "name",
            "price",
            "quantity",
            "condition",
        ]

        for field in fields_to_compare:

            old_value = existing.get(field)
            new_value = new_row.get(field)

            # ------------------------------------------------
            # Text fields
            # ------------------------------------------------

            if field in {
                "main_category",
                "category",
                "brand",
                "name",
                "condition",
            }:

                old_blank = (
                    old_value is None
                    or self.clean_str(old_value) == ""
                )

                new_blank = (
                    new_value is None
                    or self.clean_str(new_value) == ""
                )

                # Existing blank, new value supplied
                if old_blank and not new_blank:

                    existing[field] = new_value
                    continue

                # New value blank
                if new_blank:
                    continue

                if (
                    self.normalize_key(old_value)
                    != self.normalize_key(new_value)
                ):

                    conflicts.append(
                        (
                            field,
                            old_value,
                            new_value,
                        )
                    )

                continue

            # ------------------------------------------------
            # Numeric fields
            #
            # A blank numeric CSV value becomes the default
            # 0 / 0.00. We therefore do not treat zero as
            # a conflict when another duplicate row contains
            # a meaningful value.
            # ------------------------------------------------

            if field == "price":

                old_value = (
                    old_value
                    if old_value is not None
                    else Decimal("0.00")
                )

                new_value = (
                    new_value
                    if new_value is not None
                    else Decimal("0.00")
                )

                if (
                    old_value == Decimal("0.00")
                    and new_value != Decimal("0.00")
                ):

                    existing[field] = new_value
                    continue

                if (
                    new_value == Decimal("0.00")
                    and old_value != Decimal("0.00")
                ):

                    continue

            elif field == "quantity":

                old_value = (
                    old_value
                    if old_value is not None
                    else 0
                )

                new_value = (
                    new_value
                    if new_value is not None
                    else 0
                )

                if old_value == 0 and new_value != 0:

                    existing[field] = new_value
                    continue

                if new_value == 0 and old_value != 0:

                    continue

            # ------------------------------------------------
            # Actual conflict
            # ------------------------------------------------

            if old_value != new_value:

                conflicts.append(
                    (
                        field,
                        old_value,
                        new_value,
                    )
                )

        if conflicts:

            message_lines = [
                "",
                "Conflicting data found for duplicate "
                f"part number: {part_number}",
                "",
                "Existing merged data:",
                f"  {existing}",
                "",
                f"Conflicting CSV row: {row_number}",
                f"  {new_row}",
                "",
                "Conflicting fields:",
            ]

            for (
                field,
                old_value,
                new_value,
            ) in conflicts:

                message_lines.append(
                    f"  {field}: "
                    f"{old_value!r} != {new_value!r}"
                )

            raise CommandError(
                "\n".join(message_lines)
            )

        return existing

    # ========================================================
    # PART VALIDATION
    # ========================================================

    def validate_parts(self, rows):
        """
        Validate and consolidate parts.csv.

        Blank rows and rows without part numbers are skipped.

        Duplicate part numbers are merged.
        """

        self.validate_columns(
            rows,
            [
                "part_number",
                "main_category",
                "category",
                "brand",
                "name",
                "price",
                "quantity",
                "condition",
            ],
            "parts.csv",
        )

        unique_parts = {}

        blank_rows = 0
        missing_part_number_rows = 0
        duplicate_rows = 0

        skipped_rows = []

        for row_number, row in enumerate(
            rows,
            start=2,
        ):

            # ------------------------------------------------
            # Completely blank row
            # ------------------------------------------------

            if self.is_blank_row(row):

                blank_rows += 1

                continue

            # ------------------------------------------------
            # Normalize
            # ------------------------------------------------

            normalized = self.normalize_part_row(
                row
            )

            # ------------------------------------------------
            # Missing part number
            # ------------------------------------------------

            if normalized is None:

                missing_part_number_rows += 1

                if len(skipped_rows) < 50:

                    skipped_rows.append(
                        (
                            row_number,
                            "blank part_number",
                        )
                    )

                continue

            part_number = normalized[
                "part_number"
            ]

            # ------------------------------------------------
            # Duplicate part number
            # ------------------------------------------------

            if part_number in unique_parts:

                duplicate_rows += 1

                unique_parts[
                    part_number
                ] = self.merge_part_rows(
                    unique_parts[
                        part_number
                    ],
                    normalized,
                    row_number,
                    part_number,
                )

            else:

                unique_parts[
                    part_number
                ] = normalized

        return {
            "unique_parts": unique_parts,
            "blank_rows": blank_rows,
            "missing_part_number_rows": (
                missing_part_number_rows
            ),
            "duplicate_rows": duplicate_rows,
            "skipped_rows": skipped_rows,
        }

    # ========================================================
    # IMAGE HANDLING
    # ========================================================

    def find_part_image(
        self,
        part_number,
        brand,
        category,
    ):
        """
        Image priority:

        1. Exact:
           media/parts/<PART_NUMBER>.png

        2. Brand/category fallback

        3. Missing
        """

        media_dir = (
            self.get_media_parts_directory()
        )

        part_number = (
            self.normalize_part_number(
                part_number
            )
        )

        brand_key = self.normalize_key(
            brand
        )

        category_key = self.normalize_key(
            category
        )

        # ----------------------------------------------------
        # Exact part-number image
        # ----------------------------------------------------

        exact_filename = (
            f"{part_number}.png"
        )

        exact_path = os.path.join(
            media_dir,
            exact_filename,
        )

        if os.path.exists(exact_path):

            return (
                f"parts/{exact_filename}",
                "exact",
            )

        # ----------------------------------------------------
        # Fallback image
        # ----------------------------------------------------

        fallback_filename = (
            FALLBACK_IMAGES.get(
                (
                    brand_key,
                    category_key,
                )
            )
        )

        if fallback_filename:

            fallback_path = os.path.join(
                media_dir,
                fallback_filename,
            )

            if os.path.exists(
                fallback_path
            ):

                return (
                    f"parts/{fallback_filename}",
                    "fallback",
                )

        return (
            "",
            "missing",
        )

    def attach_image(
        self,
        part,
        part_number,
        brand,
        category,
    ):
        """
        Attach image path to Part.
        """

        image_path, image_type = (
            self.find_part_image(
                part_number,
                brand,
                category,
            )
        )

        if image_path:

            part.image = image_path

            return image_type

        return "missing"

    # ========================================================
    # VALIDATE RELATED CSV REFERENCES
    # ========================================================

    def validate_references(
        self,
        fitment_rows,
        oe_rows,
        specification_rows,
        valid_part_numbers,
    ):
        """
        Validate references while allowing blank/incomplete
        manufacturer rows.

        Only a non-blank part number that doesn't exist in
        parts.csv is reported as an unknown reference.
        """

        warnings = []

        # ----------------------------------------------------
        # Fitments
        # ----------------------------------------------------

        for row_number, row in enumerate(
            fitment_rows,
            start=2,
        ):

            if self.is_blank_row(row):
                continue

            part_number = (
                self.normalize_part_number(
                    row.get("part_number")
                )
            )

            if (
                part_number
                and part_number
                not in valid_part_numbers
            ):

                warnings.append(
                    "fitment.csv row "
                    f"{row_number}: unknown "
                    f"part number "
                    f"{part_number}"
                )

        # ----------------------------------------------------
        # OE numbers
        # ----------------------------------------------------

        for row_number, row in enumerate(
            oe_rows,
            start=2,
        ):

            if self.is_blank_row(row):
                continue

            part_number = (
                self.normalize_part_number(
                    row.get("part_number")
                )
            )

            if (
                part_number
                and part_number
                not in valid_part_numbers
            ):

                warnings.append(
                    "oe_numbers.csv row "
                    f"{row_number}: unknown "
                    f"part number "
                    f"{part_number}"
                )

        # ----------------------------------------------------
        # Specifications
        # ----------------------------------------------------

        for row_number, row in enumerate(
            specification_rows,
            start=2,
        ):

            if self.is_blank_row(row):
                continue

            part_number = (
                self.normalize_part_number(
                    row.get("part_number")
                )
            )

            if (
                part_number
                and part_number
                not in valid_part_numbers
            ):

                warnings.append(
                    "specifications.csv row "
                    f"{row_number}: unknown "
                    f"part number "
                    f"{part_number}"
                )

        return warnings

    # ========================================================
    # IMAGE VALIDATION
    # ========================================================

    def validate_images(
        self,
        unique_parts,
    ):
        """
        Check image availability without changing DB.
        """

        exact_count = 0
        fallback_count = 0
        missing_count = 0

        missing_parts = []

        for part_number, row in (
            unique_parts.items()
        ):

            (
                image_path,
                image_type,
            ) = self.find_part_image(
                part_number,
                row.get("brand"),
                row.get("category"),
            )

            if image_type == "exact":

                exact_count += 1

            elif image_type == "fallback":

                fallback_count += 1

            else:

                missing_count += 1

                missing_parts.append(
                    part_number
                )

        return {
            "exact": exact_count,
            "fallback": fallback_count,
            "missing": missing_count,
            "missing_parts": missing_parts,
        }

    # ========================================================
    # RELATED CSV QUALITY COUNTS
    # ========================================================

    def analyze_fitments(
        self,
        rows,
        valid_part_numbers,
    ):
        """
        Analyze fitment rows without changing DB.
        """

        blank_rows = 0
        incomplete_rows = 0
        valid_rows = 0
        unknown_parts = 0

        skipped_examples = []

        for row_number, row in enumerate(
            rows,
            start=2,
        ):

            if self.is_blank_row(row):

                blank_rows += 1
                continue

            part_number = (
                self.normalize_part_number(
                    row.get("part_number")
                )
            )

            make = self.clean_str(
                row.get("make")
            )

            model = self.clean_str(
                row.get("model")
            )

            if not part_number:

                incomplete_rows += 1

                if len(skipped_examples) < 50:

                    skipped_examples.append(
                        (
                            row_number,
                            "blank part_number",
                        )
                    )

                continue

            if (
                not make
                or not model
            ):

                incomplete_rows += 1

                if len(skipped_examples) < 50:

                    skipped_examples.append(
                        (
                            row_number,
                            "blank make or model",
                        )
                    )

                continue

            if part_number not in valid_part_numbers:

                unknown_parts += 1
                continue

            valid_rows += 1

        return {
            "blank_rows": blank_rows,
            "incomplete_rows": incomplete_rows,
            "valid_rows": valid_rows,
            "unknown_parts": unknown_parts,
            "skipped_examples": skipped_examples,
        }

    def analyze_oe_numbers(
        self,
        rows,
        valid_part_numbers,
    ):
        """
        Analyze OE rows.

        A blank OE number is intentionally skipped.
        """

        blank_rows = 0
        incomplete_rows = 0
        valid_rows = 0
        unknown_parts = 0

        skipped_examples = []

        for row_number, row in enumerate(
            rows,
            start=2,
        ):

            if self.is_blank_row(row):

                blank_rows += 1
                continue

            part_number = (
                self.normalize_part_number(
                    row.get("part_number")
                )
            )

            oe_number = self.clean_str(
                row.get("oe_number")
            )

            if not part_number:

                incomplete_rows += 1

                if len(skipped_examples) < 50:

                    skipped_examples.append(
                        (
                            row_number,
                            "blank part_number",
                        )
                    )

                continue

            if not oe_number:

                incomplete_rows += 1

                if len(skipped_examples) < 50:

                    skipped_examples.append(
                        (
                            row_number,
                            "blank oe_number",
                        )
                    )

                continue

            if part_number not in valid_part_numbers:

                unknown_parts += 1
                continue

            valid_rows += 1

        return {
            "blank_rows": blank_rows,
            "incomplete_rows": incomplete_rows,
            "valid_rows": valid_rows,
            "unknown_parts": unknown_parts,
            "skipped_examples": skipped_examples,
        }

    def analyze_specifications(
        self,
        rows,
        valid_part_numbers,
    ):
        """
        Analyze specification rows.

        A specification requires:

            part_number
            name
            value

        Missing values are skipped.
        """

        blank_rows = 0
        incomplete_rows = 0
        valid_rows = 0
        unknown_parts = 0

        skipped_examples = []

        for row_number, row in enumerate(
            rows,
            start=2,
        ):

            if self.is_blank_row(row):

                blank_rows += 1
                continue

            part_number = (
                self.normalize_part_number(
                    row.get("part_number")
                )
            )

            name = self.clean_str(
                row.get("name")
            )

            value = self.clean_str(
                row.get("value")
            )

            if not part_number:

                incomplete_rows += 1

                if len(skipped_examples) < 50:

                    skipped_examples.append(
                        (
                            row_number,
                            "blank part_number",
                        )
                    )

                continue

            if not name:

                incomplete_rows += 1

                if len(skipped_examples) < 50:

                    skipped_examples.append(
                        (
                            row_number,
                            "blank specification name",
                        )
                    )

                continue

            if not value:

                incomplete_rows += 1

                if len(skipped_examples) < 50:

                    skipped_examples.append(
                        (
                            row_number,
                            "blank specification value",
                        )
                    )

                continue

            if part_number not in valid_part_numbers:

                unknown_parts += 1
                continue

            valid_rows += 1

        return {
            "blank_rows": blank_rows,
            "incomplete_rows": incomplete_rows,
            "valid_rows": valid_rows,
            "unknown_parts": unknown_parts,
            "skipped_examples": skipped_examples,
        }

    # ========================================================
    # CLEAR EXISTING INVENTORY
    # ========================================================

    def clear_inventory(self):
        """
        Remove existing inventory.

        CASCADE relationships remove:

            Fitment
            OENumber
            Specification

        when Parts are deleted.

        User, SavedVehicle and RequestPart are preserved.
        """

        self.stdout.write(
            "\n🗑️  CLEARING EXISTING INVENTORY..."
        )

        part_count = Part.objects.count()

        fitment_count = Fitment.objects.count()

        oe_count = OENumber.objects.count()

        specification_count = (
            Specification.objects.count()
        )

        # ----------------------------------------------------
        # Delete Parts
        #
        # This cascades to:
        #   - Fitment
        #   - OENumber
        #   - Specification
        # ----------------------------------------------------

        Part.objects.all().delete()

        # ----------------------------------------------------
        # Remove orphan Vehicles
        # ----------------------------------------------------

        orphan_vehicle_count = (
            Vehicle.objects.filter(
                fitments__isnull=True
            ).count()
        )

        Vehicle.objects.filter(
            fitments__isnull=True
        ).delete()

        # ----------------------------------------------------
        # Remove orphan Categories
        # ----------------------------------------------------

        orphan_category_count = (
            Category.objects.filter(
                parts__isnull=True
            ).count()
        )

        Category.objects.filter(
            parts__isnull=True
        ).delete()

        # ----------------------------------------------------
        # Remove orphan Brands
        # ----------------------------------------------------

        orphan_brand_count = (
            Brand.objects.filter(
                parts__isnull=True
            ).count()
        )

        Brand.objects.filter(
            parts__isnull=True
        ).delete()

        # ----------------------------------------------------
        # Report
        # ----------------------------------------------------

        self.stdout.write(
            self.style.WARNING(
                f"  Parts removed: {part_count}"
            )
        )

        self.stdout.write(
            self.style.WARNING(
                f"  Fitments removed: {fitment_count}"
            )
        )

        self.stdout.write(
            self.style.WARNING(
                f"  OE numbers removed: {oe_count}"
            )
        )

        self.stdout.write(
            self.style.WARNING(
                "  Specifications removed: "
                f"{specification_count}"
            )
        )

        self.stdout.write(
            self.style.WARNING(
                "  Orphan vehicles removed: "
                f"{orphan_vehicle_count}"
            )
        )

        self.stdout.write(
            self.style.WARNING(
                "  Orphan categories removed: "
                f"{orphan_category_count}"
            )
        )

        self.stdout.write(
            self.style.WARNING(
                "  Orphan brands removed: "
                f"{orphan_brand_count}"
            )
        )

        self.stdout.write(
            self.style.SUCCESS(
                "  User, SavedVehicle and RequestPart "
                "records were preserved."
            )
        )

    # ========================================================
    # IMPORT PARTS
    # ========================================================

    def import_parts(
        self,
        unique_parts,
    ):
        """
        Create exactly one Part for each unique part number.
        """

        self.stdout.write(
            "\n📦 IMPORTING PARTS..."
        )

        created_count = 0

        exact_images = 0
        fallback_images = 0
        missing_images = 0

        for (
            part_number,
            row,
        ) in unique_parts.items():

            # ------------------------------------------------
            # Category
            # ------------------------------------------------

            category_name = (
                row["category"]
                or row["main_category"]
                or "Uncategorized"
            )

            category_slug = (
                category_name
                .strip()
                .lower()
                .replace(" ", "-")
            )

            category, _ = (
                Category.objects.get_or_create(
                    slug=category_slug,
                    defaults={
                        "name": category_name,
                    },
                )
            )

            # ------------------------------------------------
            # Brand
            # ------------------------------------------------

            brand = None

            if row["brand"]:

                brand_name = row["brand"]

                brand_slug = (
                    brand_name
                    .strip()
                    .lower()
                    .replace(" ", "-")
                )

                brand, _ = (
                    Brand.objects.get_or_create(
                        slug=brand_slug,
                        defaults={
                            "name": brand_name,
                        },
                    )
                )

            # ------------------------------------------------
            # Create Part
            # ------------------------------------------------

            part = Part.objects.create(
                part_number=part_number,
                name=(
                    row["name"]
                    or part_number
                ),
                category=category,
                brand=brand,
                price=row["price"],
                quantity=row["quantity"],
                condition=row["condition"],
                is_active=True,
            )

            # ------------------------------------------------
            # Image
            # ------------------------------------------------

            image_type = self.attach_image(
                part,
                part_number,
                row["brand"],
                row["category"],
            )

            part.save(
                update_fields=[
                    "image",
                ]
            )

            if image_type == "exact":

                exact_images += 1

            elif image_type == "fallback":

                fallback_images += 1

            else:

                missing_images += 1

            created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"  Parts created: {created_count}"
            )
        )

        self.stdout.write(
            f"  Exact images:    {exact_images}"
        )

        self.stdout.write(
            f"  Fallback images: {fallback_images}"
        )

        self.stdout.write(
            f"  Missing images:  {missing_images}"
        )

        return {
            "created": created_count,
            "exact_images": exact_images,
            "fallback_images": fallback_images,
            "missing_images": missing_images,
        }

    # ========================================================
    # IMPORT FITMENTS
    # ========================================================

    def import_fitments(self, rows):
        """
        Import fitments.

        Incomplete manufacturer rows are skipped.
        """

        self.stdout.write(
            "\n🚗 IMPORTING FITMENTS..."
        )

        created_count = 0
        skipped_count = 0
        blank_row_count = 0

        seen_fitments = set()

        for row_number, row in enumerate(
            rows,
            start=2,
        ):

            if self.is_blank_row(row):

                blank_row_count += 1
                continue

            part_number = (
                self.normalize_part_number(
                    row.get("part_number")
                )
            )

            make = self.clean_str(
                row.get("make")
            )

            model = self.clean_str(
                row.get("model")
            )

            year_range = self.clean_str(
                row.get("year_range")
            )

            capacity = self.clean_str(
                row.get("capacity")
            )

            engine = self.clean_str(
                row.get("engine")
            )

            model_type = self.clean_str(
                row.get("model_type")
            )

            # ------------------------------------------------
            # Required fitment identity
            # ------------------------------------------------

            if not part_number:

                skipped_count += 1
                continue

            if not make or not model:

                skipped_count += 1
                continue

            try:

                part = Part.objects.get(
                    part_number=part_number
                )

            except Part.DoesNotExist:

                skipped_count += 1
                continue

            # ------------------------------------------------
            # Vehicle
            # ------------------------------------------------

            vehicle, _ = (
                Vehicle.objects.get_or_create(
                    make=make,
                    model=model,
                    year_range=year_range,
                    engine=engine,
                )
            )

            # ------------------------------------------------
            # Prevent duplicate fitments
            # ------------------------------------------------

            fitment_key = (
                part.id,
                vehicle.id,
                capacity,
                model_type,
            )

            if fitment_key in seen_fitments:

                continue

            seen_fitments.add(
                fitment_key
            )

            existing = (
                Fitment.objects.filter(
                    part=part,
                    vehicle=vehicle,
                    capacity=capacity,
                    model_type=model_type,
                ).exists()
            )

            if existing:
                continue

            Fitment.objects.create(
                part=part,
                vehicle=vehicle,
                capacity=capacity,
                model_type=model_type,
            )

            created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"  Fitments created: "
                f"{created_count}"
            )
        )

        if blank_row_count:

            self.stdout.write(
                f"  Completely blank rows skipped: "
                f"{blank_row_count}"
            )

        if skipped_count:

            self.stdout.write(
                self.style.WARNING(
                    f"  Incomplete/invalid rows skipped: "
                    f"{skipped_count}"
                )
            )

        return created_count

    # ========================================================
    # IMPORT OE NUMBERS
    # ========================================================

    def import_oe_numbers(self, rows):
        """
        Import OE numbers.

        Blank OE numbers are intentionally skipped.
        """

        self.stdout.write(
            "\n🔢 IMPORTING OE NUMBERS..."
        )

        created_count = 0
        skipped_count = 0
        blank_row_count = 0

        seen = set()

        for row_number, row in enumerate(
            rows,
            start=2,
        ):

            if self.is_blank_row(row):

                blank_row_count += 1
                continue

            part_number = (
                self.normalize_part_number(
                    row.get("part_number")
                )
            )

            manufacturer = self.clean_str(
                row.get("manufacturer")
            )

            oe_number = self.clean_str(
                row.get("oe_number")
            )

            # ------------------------------------------------
            # Part number required
            # ------------------------------------------------

            if not part_number:

                skipped_count += 1
                continue

            # ------------------------------------------------
            # OE number required
            # ------------------------------------------------

            if not oe_number:

                skipped_count += 1
                continue

            try:

                part = Part.objects.get(
                    part_number=part_number
                )

            except Part.DoesNotExist:

                skipped_count += 1
                continue

            key = (
                part.id,
                self.normalize_key(
                    manufacturer
                ),
                self.normalize_key(
                    oe_number
                ),
            )

            if key in seen:
                continue

            seen.add(key)

            exists = (
                OENumber.objects.filter(
                    part=part,
                    manufacturer=manufacturer,
                    oe_number=oe_number,
                ).exists()
            )

            if exists:
                continue

            OENumber.objects.create(
                part=part,
                manufacturer=manufacturer,
                oe_number=oe_number,
            )

            created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"  OE numbers created: "
                f"{created_count}"
            )
        )

        if blank_row_count:

            self.stdout.write(
                f"  Completely blank rows skipped: "
                f"{blank_row_count}"
            )

        if skipped_count:

            self.stdout.write(
                self.style.WARNING(
                    f"  Incomplete/invalid rows skipped: "
                    f"{skipped_count}"
                )
            )

        return created_count

    # ========================================================
    # IMPORT SPECIFICATIONS
    # ========================================================

    def import_specifications(self, rows):
        """
        Import every valid specification row.

        Each column/value pair remains a separate
        Specification record.
        """

        self.stdout.write(
            "\n📋 IMPORTING SPECIFICATIONS..."
        )

        created_count = 0
        skipped_count = 0
        blank_row_count = 0

        seen = set()

        for row_number, row in enumerate(
            rows,
            start=2,
        ):

            if self.is_blank_row(row):

                blank_row_count += 1
                continue

            part_number = (
                self.normalize_part_number(
                    row.get("part_number")
                )
            )

            name = self.clean_str(
                row.get("name")
            )

            value = self.clean_str(
                row.get("value")
            )

            # ------------------------------------------------
            # Required fields
            # ------------------------------------------------

            if not part_number:

                skipped_count += 1
                continue

            if not name:

                skipped_count += 1
                continue

            if not value:

                skipped_count += 1
                continue

            try:

                part = Part.objects.get(
                    part_number=part_number
                )

            except Part.DoesNotExist:

                skipped_count += 1
                continue

            key = (
                part.id,
                self.normalize_key(name),
                value,
            )

            if key in seen:

                continue

            seen.add(key)

            exists = (
                Specification.objects.filter(
                    part=part,
                    name=name,
                    value=value,
                ).exists()
            )

            if exists:
                continue

            Specification.objects.create(
                part=part,
                name=name,
                value=value,
            )

            created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"  Specifications created: "
                f"{created_count}"
            )
        )

        if blank_row_count:

            self.stdout.write(
                f"  Completely blank rows skipped: "
                f"{blank_row_count}"
            )

        if skipped_count:

            self.stdout.write(
                self.style.WARNING(
                    f"  Incomplete/invalid rows skipped: "
                    f"{skipped_count}"
                )
            )

        return created_count

    # ========================================================
    # FINAL DATABASE COUNTS
    # ========================================================

    def show_final_counts(self):

        self.stdout.write(
            "\n============================================"
        )

        self.stdout.write(
            "📊 FINAL INVENTORY COUNTS"
        )

        self.stdout.write(
            "============================================"
        )

        self.stdout.write(
            f"Parts:          {Part.objects.count()}"
        )

        self.stdout.write(
            f"Categories:     {Category.objects.count()}"
        )

        self.stdout.write(
            f"Brands:         {Brand.objects.count()}"
        )

        self.stdout.write(
            f"Vehicles:       {Vehicle.objects.count()}"
        )

        self.stdout.write(
            f"Fitments:       {Fitment.objects.count()}"
        )

        self.stdout.write(
            f"OE Numbers:     {OENumber.objects.count()}"
        )

        self.stdout.write(
            f"Specifications: "
            f"{Specification.objects.count()}"
        )

        self.stdout.write(
            "============================================"
        )

    # ========================================================
    # DRY RUN
    # ========================================================

    def run_dry_run(
        self,
        parts_rows,
        fitment_rows,
        oe_rows,
        specification_rows,
    ):
        """
        Complete validation without changing the database.
        """

        self.stdout.write(
            "\n🔍 VALIDATING CSV FILES..."
        )

        # ====================================================
        # PARTS
        # ====================================================

        parts_analysis = (
            self.validate_parts(
                parts_rows
            )
        )

        unique_parts = (
            parts_analysis[
                "unique_parts"
            ]
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"\nPARTS"
            )
        )

        self.stdout.write(
            f"  Rows read: "
            f"{len(parts_rows)}"
        )

        self.stdout.write(
            f"  Unique parts: "
            f"{len(unique_parts)}"
        )

        self.stdout.write(
            f"  Duplicate rows merged: "
            f"{parts_analysis['duplicate_rows']}"
        )

        self.stdout.write(
            f"  Completely blank rows skipped: "
            f"{parts_analysis['blank_rows']}"
        )

        self.stdout.write(
            f"  Missing part_number rows skipped: "
            f"{parts_analysis['missing_part_number_rows']}"
        )

        # ====================================================
        # FITMENT HEADER
        # ====================================================

        self.validate_columns(
            fitment_rows,
            [
                "part_number",
                "make",
                "model",
                "year_range",
                "capacity",
                "engine",
                "model_type",
            ],
            "fitment.csv",
        )

        # ====================================================
        # OE HEADER
        # ====================================================

        self.validate_columns(
            oe_rows,
            [
                "part_number",
                "manufacturer",
                "oe_number",
            ],
            "oe_numbers.csv",
        )

        # ====================================================
        # SPECIFICATION HEADER
        # ====================================================

        self.validate_columns(
            specification_rows,
            [
                "part_number",
                "name",
                "value",
            ],
            "specifications.csv",
        )

        # ====================================================
        # FITMENT ANALYSIS
        # ====================================================

        fitment_analysis = (
            self.analyze_fitments(
                fitment_rows,
                set(unique_parts.keys()),
            )
        )

        self.stdout.write(
            self.style.SUCCESS(
                "\nFITMENTS"
            )
        )

        self.stdout.write(
            f"  Rows read: "
            f"{len(fitment_rows)}"
        )

        self.stdout.write(
            f"  Valid fitments: "
            f"{fitment_analysis['valid_rows']}"
        )

        self.stdout.write(
            f"  Completely blank rows skipped: "
            f"{fitment_analysis['blank_rows']}"
        )

        self.stdout.write(
            f"  Incomplete rows skipped: "
            f"{fitment_analysis['incomplete_rows']}"
        )

        self.stdout.write(
            f"  Unknown part references: "
            f"{fitment_analysis['unknown_parts']}"
        )

        # ====================================================
        # OE ANALYSIS
        # ====================================================

        oe_analysis = (
            self.analyze_oe_numbers(
                oe_rows,
                set(unique_parts.keys()),
            )
        )

        self.stdout.write(
            self.style.SUCCESS(
                "\nOE NUMBERS"
            )
        )

        self.stdout.write(
            f"  Rows read: "
            f"{len(oe_rows)}"
        )

        self.stdout.write(
            f"  Valid OE numbers: "
            f"{oe_analysis['valid_rows']}"
        )

        self.stdout.write(
            f"  Completely blank rows skipped: "
            f"{oe_analysis['blank_rows']}"
        )

        self.stdout.write(
            f"  Incomplete rows skipped: "
            f"{oe_analysis['incomplete_rows']}"
        )

        self.stdout.write(
            f"  Unknown part references: "
            f"{oe_analysis['unknown_parts']}"
        )

        # ====================================================
        # SPECIFICATION ANALYSIS
        # ====================================================

        specification_analysis = (
            self.analyze_specifications(
                specification_rows,
                set(unique_parts.keys()),
            )
        )

        self.stdout.write(
            self.style.SUCCESS(
                "\nSPECIFICATIONS"
            )
        )

        self.stdout.write(
            f"  Rows read: "
            f"{len(specification_rows)}"
        )

        self.stdout.write(
            f"  Valid specifications: "
            f"{specification_analysis['valid_rows']}"
        )

        self.stdout.write(
            f"  Completely blank rows skipped: "
            f"{specification_analysis['blank_rows']}"
        )

        self.stdout.write(
            f"  Incomplete rows skipped: "
            f"{specification_analysis['incomplete_rows']}"
        )

        self.stdout.write(
            f"  Unknown part references: "
            f"{specification_analysis['unknown_parts']}"
        )

        # ====================================================
        # REFERENCE WARNINGS
        # ====================================================

        warnings = self.validate_references(
            fitment_rows,
            oe_rows,
            specification_rows,
            set(unique_parts.keys()),
        )

        if warnings:

            self.stdout.write(
                self.style.WARNING(
                    "\n⚠️  UNKNOWN PART REFERENCES"
                )
            )

            for warning in warnings[:50]:

                self.stdout.write(
                    f"  - {warning}"
                )

            if len(warnings) > 50:

                self.stdout.write(
                    self.style.WARNING(
                        f"  ...and "
                        f"{len(warnings) - 50} "
                        f"more."
                    )
                )

        # ====================================================
        # IMAGE CHECK
        # ====================================================

        image_summary = (
            self.validate_images(
                unique_parts
            )
        )

        self.stdout.write(
            self.style.SUCCESS(
                "\n🖼️  IMAGE CHECK"
            )
        )

        self.stdout.write(
            f"  Exact images:    "
            f"{image_summary['exact']}"
        )

        self.stdout.write(
            f"  Fallback images: "
            f"{image_summary['fallback']}"
        )

        self.stdout.write(
            f"  Missing images:  "
            f"{image_summary['missing']}"
        )

        if image_summary[
            "missing_parts"
        ]:

            self.stdout.write(
                self.style.WARNING(
                    "\n  Parts without images "
                    "(first 50):"
                )
            )

            for part_number in (
                image_summary[
                    "missing_parts"
                ][:50]
            ):

                self.stdout.write(
                    f"    - {part_number}"
                )

        # ====================================================
        # SKIPPED PART ROW EXAMPLES
        # ====================================================

        if parts_analysis[
            "skipped_rows"
        ]:

            self.stdout.write(
                self.style.WARNING(
                    "\n⚠️  SKIPPED PART ROWS "
                    "(first 50):"
                )
            )

            for (
                row_number,
                reason,
            ) in parts_analysis[
                "skipped_rows"
            ]:

                self.stdout.write(
                    f"  Row {row_number}: "
                    f"{reason}"
                )

        # ====================================================
        # FINAL DRY RUN SUMMARY
        # ====================================================

        self.stdout.write(
            "\n============================================"
        )

        self.stdout.write(
            self.style.SUCCESS(
                "✅ DRY RUN PASSED"
            )
        )

        self.stdout.write(
            "============================================"
        )

        self.stdout.write(
            f"\nUnique parts to import: "
            f"{len(unique_parts)}"
        )

        self.stdout.write(
            f"Valid fitments: "
            f"{fitment_analysis['valid_rows']}"
        )

        self.stdout.write(
            f"Valid OE numbers: "
            f"{oe_analysis['valid_rows']}"
        )

        self.stdout.write(
            f"Valid specifications: "
            f"{specification_analysis['valid_rows']}"
        )

        self.stdout.write(
            "\nBlank/incomplete manufacturer "
            "records are skipped rather than "
            "aborting the import."
        )

        self.stdout.write(
            "\nNo database changes were made."
        )

        self.stdout.write(
            "\nRun with --replace after reviewing "
            "this report."
        )

    # ========================================================
    # COMMAND ENTRY POINT
    # ========================================================

    def handle(
        self,
        *args,
        **options,
    ):

        dry_run = options.get(
            "dry_run"
        )

        replace = options.get(
            "replace"
        )

        self.stdout.write(
            "\n============================================"
        )

        self.stdout.write(
            "🚀 INVENTORY IMPORT STARTED"
        )

        self.stdout.write(
            "============================================"
        )

        # ====================================================
        # LOCATE CSV FILES
        # ====================================================

        parts_file = self.find_csv(
            "parts.csv"
        )

        fitment_file = self.find_csv(
            "fitments.csv",
            "fitment.csv",
        )

        oe_file = self.find_csv(
            "oe_numbers.csv",
            "oe_number.csv",
        )

        specification_file = self.find_csv(
            "specifications.csv",
            "specification.csv",
        )

        missing_files = []

        if not parts_file:
            missing_files.append(
                "parts.csv"
            )

        if not fitment_file:
            missing_files.append(
                "fitment.csv"
            )

        if not oe_file:
            missing_files.append(
                "oe_numbers.csv"
            )

        if not specification_file:
            missing_files.append(
                "specifications.csv"
            )

        if missing_files:

            raise CommandError(
                "\nMissing required CSV files:\n\n"
                + "\n".join(
                    f"  - {filename}"
                    for filename in missing_files
                )
                + "\n\nExpected location:\n"
                + self.get_data_directory()
            )

        # ====================================================
        # READ CSV FILES
        # ====================================================

        self.stdout.write(
            "\n📂 READING CSV FILES..."
        )

        parts_rows = self.read_csv_safe(
            parts_file
        )

        fitment_rows = self.read_csv_safe(
            fitment_file
        )

        oe_rows = self.read_csv_safe(
            oe_file
        )

        specification_rows = (
            self.read_csv_safe(
                specification_file
            )
        )

        self.stdout.write(
            f"  parts.csv: "
            f"{len(parts_rows)} rows"
        )

        self.stdout.write(
            f"  fitment.csv: "
            f"{len(fitment_rows)} rows"
        )

        self.stdout.write(
            f"  oe_numbers.csv: "
            f"{len(oe_rows)} rows"
        )

        self.stdout.write(
            f"  specifications.csv: "
            f"{len(specification_rows)} rows"
        )

        # ====================================================
        # DRY RUN
        # ====================================================

        if dry_run:

            self.run_dry_run(
                parts_rows,
                fitment_rows,
                oe_rows,
                specification_rows,
            )

            return

        # ====================================================
        # SAFETY
        # ====================================================

        if not replace:

            raise CommandError(
                "\nThe database will not be changed "
                "without --replace.\n\n"
                "First run:\n\n"
                "    python manage.py import_data --dry-run\n\n"
                "Then, if the validation passes:\n\n"
                "    python manage.py import_data --replace"
            )

        # ====================================================
        # VALIDATE BEFORE DATABASE CHANGES
        # ====================================================

        self.stdout.write(
            "\n🔍 VALIDATING DATA BEFORE IMPORT..."
        )

        parts_analysis = (
            self.validate_parts(
                parts_rows
            )
        )

        unique_parts = (
            parts_analysis[
                "unique_parts"
            ]
        )

        self.validate_columns(
            fitment_rows,
            [
                "part_number",
                "make",
                "model",
                "year_range",
                "capacity",
                "engine",
                "model_type",
            ],
            "fitment.csv",
        )

        self.validate_columns(
            oe_rows,
            [
                "part_number",
                "manufacturer",
                "oe_number",
            ],
            "oe_numbers.csv",
        )

        self.validate_columns(
            specification_rows,
            [
                "part_number",
                "name",
                "value",
            ],
            "specifications.csv",
        )

        warnings = self.validate_references(
            fitment_rows,
            oe_rows,
            specification_rows,
            set(unique_parts.keys()),
        )

        if warnings:

            self.stdout.write(
                self.style.WARNING(
                    f"\n⚠️  {len(warnings)} "
                    "unknown part references detected."
                )
            )

            for warning in warnings[:50]:

                self.stdout.write(
                    f"  - {warning}"
                )

        # ====================================================
        # TRANSACTION
        # ====================================================

        self.stdout.write(
            "\n💾 REPLACING INVENTORY..."
        )

        try:

            with transaction.atomic():

                self.clear_inventory()

                parts_summary = (
                    self.import_parts(
                        unique_parts
                    )
                )

                fitment_count = (
                    self.import_fitments(
                        fitment_rows
                    )
                )

                oe_count = (
                    self.import_oe_numbers(
                        oe_rows
                    )
                )

                specification_count = (
                    self.import_specifications(
                        specification_rows
                    )
                )

        except Exception as exc:

            self.stdout.write(
                self.style.ERROR(
                    "\n❌ IMPORT FAILED."
                )
            )

            self.stdout.write(
                "The database transaction was "
                "rolled back."
            )

            raise CommandError(
                str(exc)
            ) from exc

        # ====================================================
        # FINAL REPORT
        # ====================================================

        self.show_final_counts()

        self.stdout.write(
            "\n============================================"
        )

        self.stdout.write(
            self.style.SUCCESS(
                "✅ INVENTORY IMPORT COMPLETED"
            )
        )

        self.stdout.write(
            "============================================"
        )

        self.stdout.write(
            f"\nUnique parts imported: "
            f"{parts_summary['created']}"
        )

        self.stdout.write(
            f"Duplicate part rows merged: "
            f"{parts_analysis['duplicate_rows']}"
        )

        self.stdout.write(
            f"Blank part rows skipped: "
            f"{parts_analysis['blank_rows']}"
        )

        self.stdout.write(
            f"Missing part_number rows skipped: "
            f"{parts_analysis['missing_part_number_rows']}"
        )

        self.stdout.write(
            f"Fitments imported: "
            f"{fitment_count}"
        )

        self.stdout.write(
            f"OE numbers imported: "
            f"{oe_count}"
        )

        self.stdout.write(
            f"Specifications imported: "
            f"{specification_count}"
        )

        self.stdout.write(
            f"Exact images: "
            f"{parts_summary['exact_images']}"
        )

        self.stdout.write(
            f"Fallback images: "
            f"{parts_summary['fallback_images']}"
        )

        self.stdout.write(
            f"Missing images: "
            f"{parts_summary['missing_images']}"
        )

        self.stdout.write(
            "\nUser accounts, SavedVehicle records, "
            "and RequestPart records were preserved."
        )

    # ========================================================
    # COMMAND ARGUMENTS
    # ========================================================

    def add_arguments(self, parser):

        parser.add_argument(
            "--dry-run",
            action="store_true",
            help=(
                "Validate CSV files and report what "
                "would be imported without changing "
                "the database."
            ),
        )

        parser.add_argument(
            "--replace",
            action="store_true",
            help=(
                "Replace the existing inventory with "
                "the CSV inventory."
            ),
        )
