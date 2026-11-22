from django import forms
from django.db import transaction

from guests.models import RSVP, Guest

ATTENDING_CHOICES = [
    ('yes', 'Accept with pleasure'),
    ('no', 'Regretfully decline'),
]

GUEST_LIST_ERROR = 'Please find your name on the guest list.'


class RSVPForm(forms.Form):
    # Set by the name search in the template: only guests on the guest list
    # can RSVP. Rendered by hand as a hidden input.
    guest = forms.ModelChoiceField(
        queryset=Guest.objects.all(),
        widget=forms.HiddenInput,
        error_messages={'required': GUEST_LIST_ERROR, 'invalid_choice': GUEST_LIST_ERROR},
    )
    # Other guests on the list they're also answering for, added through a
    # second name search and rendered as checkboxes in the template.
    guests = forms.ModelMultipleChoiceField(queryset=Guest.objects.all(), required=False)
    is_attending = forms.ChoiceField(choices=ATTENDING_CHOICES, widget=forms.RadioSelect)

    @property
    def selected_guest(self):
        """The guest picked in a bound form, so the template can re-show their name."""
        if not self.is_bound:
            return None
        try:
            return self.fields['guest'].clean(self['guest'].value())
        except forms.ValidationError:
            return None

    @property
    def other_guests(self):
        """The other guests added in a bound form, so the template can re-show them."""
        if not self.is_bound:
            return []
        try:
            return list(self.fields['guests'].clean(self['guests'].value()))
        except forms.ValidationError:
            return []

    @transaction.atomic
    def save(self):
        """Create one RSVP per guest responded for, and return them."""
        submitter = self.cleaned_data['guest']
        is_attending = self.cleaned_data['is_attending'] == 'yes'
        guests = {submitter, *self.cleaned_data['guests']}
        rsvps = RSVP.objects.bulk_create([
            RSVP(guest=guest, submitted_by=submitter, is_attending=is_attending)
            for guest in guests
        ])
        Guest.objects.filter(pk__in=[g.pk for g in guests]).update(is_attending=is_attending)
        return rsvps
