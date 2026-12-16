from django import forms
from django.core.validators import RegexValidator

from .models import RequestPart

from .models import SavedVehicle

from .models import (
    RequestPart,
    SavedVehicle,
    Vehicle,
)

from django import forms
from django.core.validators import RegexValidator

from .models import (
    RequestPart,
    SavedVehicle,
    Vehicle,
)


# ==========================================================
# REQUEST PART FORM
# ==========================================================

class RequestPartForm(forms.ModelForm):
    """
    Form used by customers to request vehicle parts that
    are not currently available in inventory.

    Vehicle Make → Model → Year → Engine are selected using
    the same dependent dropdown system used by Add Vehicle.
    """

    phone = forms.CharField(
        validators=[
            RegexValidator(
                regex=r'^[0-9+\-\s()]+$',
                message="Please enter a valid phone number."
            )
        ]
    )

    class Meta:

        model = RequestPart

        fields = [

            # ==========================================
            # VEHICLE INFORMATION
            # ==========================================

            "vehicle_make",
            "vehicle_model",
            "vehicle_year",
            "engine_size",
            "fuel_type",

            # ==========================================
            # PART INFORMATION
            # ==========================================

            "part_name",
            "oem_number",
            "quantity",
            "urgency",
            "preferred_part",

            # ==========================================
            # UPLOADS
            # ==========================================

            "part_photo",
            "old_part_photo",
            "vin_photo",

            # ==========================================
            # CUSTOMER INFORMATION
            # ==========================================

            "customer_name",
            "phone",
            "email",

            # ==========================================
            # NOTES
            # ==========================================

            "notes",
        ]

        widgets = {

            # ==========================================
            # VEHICLE MAKE
            # ==========================================

            "vehicle_make": forms.Select(
                attrs={
                    "class": "form-select",
                    "id": "make",
                }
            ),

            # ==========================================
            # VEHICLE MODEL
            # ==========================================

            "vehicle_model": forms.Select(
                attrs={
                    "class": "form-select",
                    "id": "model",
                }
            ),

            # ==========================================
            # VEHICLE YEAR
            # ==========================================

            "vehicle_year": forms.Select(
                attrs={
                    "class": "form-select",
                    "id": "year",
                }
            ),

            # ==========================================
            # ENGINE
            # ==========================================

            "engine_size": forms.Select(
                attrs={
                    "class": "form-select",
                    "id": "engine",
                }
            ),

            # ==========================================
            # FUEL TYPE
            # ==========================================

            "fuel_type": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. Petrol, Diesel, Hybrid",
                }
            ),

            # ==========================================
            # PART INFORMATION
            # ==========================================

            "part_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. Brake Pads, Starter Motor",
                }
            ),

            "oem_number": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Optional OEM Number",
                }
            ),

            "quantity": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1,
                }
            ),

            "urgency": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),

            "preferred_part": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),

            # ==========================================
            # FILE UPLOADS
            # ==========================================

            "part_photo": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                }
            ),

            "old_part_photo": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                }
            ),

            "vin_photo": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                }
            ),

            # ==========================================
            # CUSTOMER
            # ==========================================

            "customer_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Full Name",
                }
            ),

            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "+254...",
                }
            ),

            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Email Address",
                }
            ),

            # ==========================================
            # NOTES
            # ==========================================

            "notes": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 5,
                    "placeholder": "Describe the part you're looking for...",
                }
            ),
        }

        labels = {

            "vehicle_make": "Vehicle Make",
            "vehicle_model": "Model",
            "vehicle_year": "Year",
            "engine_size": "Engine",
            "fuel_type": "Fuel Type",

            "part_name": "Part Name",
            "oem_number": "OEM Number",
            "quantity": "Quantity",
            "urgency": "Urgency",
            "preferred_part": "Preferred Part",

            "part_photo": "Upload Part Photo",
            "old_part_photo": "Upload Old Part",
            "vin_photo": "Upload VIN Plate",

            "customer_name": "Full Name",
            "phone": "Phone Number",
            "email": "Email Address",

            "notes": "Additional Notes",
        }

    # ======================================================
    # INITIALIZE DEPENDENT VEHICLE DROPDOWNS
    # ======================================================

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        # ==============================================
        # MAKE
        # ==============================================

        self.fields["vehicle_make"].choices = [
            ("", "Select Make")
        ] + [
            (make, make)
            for make in (
                Vehicle.objects
                .exclude(make__isnull=True)
                .exclude(make="")
                .values_list("make", flat=True)
                .distinct()
                .order_by("make")
            )
        ]

        # MODEL
        # ==============================================

        self.fields["vehicle_model"] = forms.ChoiceField(
            required=True,
            choices=[
                ("", "Select Model")
            ],
            widget=forms.Select(
                attrs={
                    "class": "form-select",
                    "id": "model",
                }
            )
        )

        # ==============================================
        # YEAR
        # ==============================================

        self.fields["vehicle_year"] = forms.ChoiceField(
            required=False,
            choices=[
                ("", "Select Year")
            ],
            widget=forms.Select(
                attrs={
                    "class": "form-select",
                    "id": "year",
                }
            )
        )

        # ==============================================
        # ENGINE
        # ==============================================

        self.fields["engine_size"] = forms.ChoiceField(
            required=False,
            choices=[
                ("", "Select Engine")
            ],
            widget=forms.Select(
                attrs={
                    "class": "form-select",
                    "id": "engine",
                }
            )
        )

        # =================================================
        # EDIT / POST-BACK SUPPORT
        # =================================================

        selected_make = self.data.get(
            "vehicle_make"
        ) or getattr(
            self.instance,
            "vehicle_make",
            None
        )

        selected_model = self.data.get(
            "vehicle_model"
        ) or getattr(
            self.instance,
            "vehicle_model",
            None
        )

        selected_year = self.data.get(
            "vehicle_year"
        ) or getattr(
            self.instance,
            "vehicle_year",
            None
        )

        # ==============================================
        # MODELS
        # ==============================================

        if selected_make:

            models = (
                Vehicle.objects
                .filter(make=selected_make)
                .exclude(model__isnull=True)
                .exclude(model="")
                .values_list("model", flat=True)
                .distinct()
                .order_by("model")
            )

            self.fields["vehicle_model"].choices += [
                (model, model)
                for model in models
            ]

        # ==============================================
        # YEARS
        # ==============================================

        if selected_make and selected_model:

            years = (
                Vehicle.objects
                .filter(
                    make=selected_make,
                    model=selected_model,
                )
                .exclude(year_range__isnull=True)
                .exclude(year_range="")
                .values_list("year_range", flat=True)
                .distinct()
                .order_by("year_range")
            )

            self.fields["vehicle_year"].choices += [
                (year, year)
                for year in years
            ]

        # ==============================================
        # ENGINES
        # ==============================================

        if selected_make and selected_model:

            engines = (
                Vehicle.objects
                .filter(
                    make=selected_make,
                    model=selected_model,
                )
            )

            if selected_year:
                engines = engines.filter(
                    year_range=selected_year
                )

            engines = (
                engines
                .exclude(engine__isnull=True)
                .exclude(engine="")
                .values_list("engine", flat=True)
                .distinct()
                .order_by("engine")
            )

            self.fields["engine_size"].choices += [
                (engine, engine)
                for engine in engines
            ]

    # ======================================================
    # VALIDATION
    # ======================================================

    def clean_vehicle_make(self):

        make = self.cleaned_data["vehicle_make"]

        if not make:
            raise forms.ValidationError(
                "Please select a vehicle make."
            )

        return make.strip()

    def clean_vehicle_model(self):

        model = self.cleaned_data["vehicle_model"]

        if not model:
            raise forms.ValidationError(
                "Please select a vehicle model."
            )

        return model.strip()

    def clean_vehicle_year(self):

        year = self.cleaned_data.get(
            "vehicle_year",
            ""
        )

        if not year:
            return ""

        return year.strip()

    def clean_engine_size(self):

        engine = self.cleaned_data.get(
            "engine_size",
            ""
        )

        if not engine:
            return ""

        return engine.strip()

    def clean_part_name(self):

        part = self.cleaned_data["part_name"]

        if not part:
            raise forms.ValidationError(
                "Please enter the part you need."
            )

        part = part.strip()

        if len(part) < 2:
            raise forms.ValidationError(
                "Please enter a valid part name."
            )

        return part

    def clean_quantity(self):

        quantity = self.cleaned_data["quantity"]

        if quantity < 1:
            raise forms.ValidationError(
                "Quantity must be at least 1."
            )

        return quantity

    def clean_customer_name(self):

        name = self.cleaned_data["customer_name"]

        if not name:
            raise forms.ValidationError(
                "Please enter your full name."
            )

        name = name.strip()

        if len(name) < 3:
            raise forms.ValidationError(
                "Please enter your full name."
            )

        return name

class SavedVehicleForm(forms.ModelForm):

    class Meta:

        model = SavedVehicle

        fields = [

            "make",

            "model",

            "year",

            "engine",

        ]

        widgets = {

            "make": forms.TextInput(attrs={

                "class": "form-control",

                "placeholder": "Toyota"

            }),

            "model": forms.TextInput(attrs={

                "class": "form-control",

                "placeholder": "Fielder"

            }),

            "year": forms.TextInput(attrs={

                "class": "form-control",

                "placeholder": "2015-2018"

            }),

            "engine": forms.TextInput(attrs={

                "class": "form-control",

                "placeholder": "1500cc"

            }),

        }

    def clean_make(self):

        return self.cleaned_data["make"].strip().title()

    def clean_model(self):

        return self.cleaned_data["model"].strip().title()

    def clean_year(self):

        year = self.cleaned_data["year"].strip()

        if len(year) < 4:

            raise forms.ValidationError(
                "Enter a valid year."
            )

        return year

    def clean_engine(self):

        return self.cleaned_data["engine"].strip()

class AddVehicleForm(forms.ModelForm):
    """
    Allows a customer to save a vehicle
    to their personal garage.
    """

    class Meta:

        model = SavedVehicle

        fields = [

            "make",
            "model",
            "year",
            "engine",

        ]

        widgets = {

            "make": forms.Select(
                attrs={
                    "class": "form-select",
                    "id": "make",
                }
            ),

            "model": forms.Select(
                attrs={
                    "class": "form-select",
                    "id": "model",
                }
            ),

            "year": forms.Select(
                attrs={
                    "class": "form-select",
                    "id": "year",
                }
            ),

            "engine": forms.Select(
                attrs={
                    "class": "form-select",
                    "id": "engine",
                }
            ),

        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        # Populate Make dropdown
        self.fields["make"].choices = [
            ("", "Select Make")
        ] + [
            (m, m)
            for m in Vehicle.objects.values_list(
                "make",
                flat=True
            ).distinct().order_by("make")
        ]

        # These will be populated by AJAX
        self.fields["model"].choices = [
            ("", "Select Model")
        ]

        self.fields["year"].choices = [
            ("", "Select Year")
        ]

        self.fields["engine"].choices = [
            ("", "Select Engine")
        ]

        # Populate values when editing an existing vehicle
        if self.instance.pk:

            self.fields["model"].choices += [
                (m, m)
                for m in Vehicle.objects.filter(
                    make=self.instance.make
                ).values_list(
                    "model",
                    flat=True
                ).distinct().order_by("model")
            ]

            self.fields["year"].choices += [
                (y, y)
                for y in Vehicle.objects.filter(
                    make=self.instance.make,
                    model=self.instance.model,
                ).values_list(
                    "year_range",
                    flat=True
                ).distinct().order_by("year_range")
            ]

            self.fields["engine"].choices += [
                (e, e)
                for e in Vehicle.objects.filter(
                    make=self.instance.make,
                    model=self.instance.model,
                    year_range=self.instance.year,
                ).values_list(
                    "engine",
                    flat=True
                ).distinct().order_by("engine")
            ]