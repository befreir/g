from django import forms


class TrackingForm(forms.Form):
    number = forms.CharField(max_length=10, label="Tracking number", widget=forms.TextInput(
        attrs={"class": "form-control", "placeholder": "e.g. GE7K2M9PQR"}))

    def clean_number(self):
        return self.cleaned_data["number"].strip().upper()
