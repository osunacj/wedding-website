from django.db import models


class Guest(models.Model):
    """
    A single guest on the guest list. Only guests on the list can RSVP.
    """
    first_name = models.TextField()
    last_name = models.TextField(blank=True, default='')
    # Mirrors the guest's latest RSVP (None until they've responded), so the
    # dashboard and admin can filter on it directly.
    is_attending = models.BooleanField(default=None, null=True)

    @property
    def name(self):
        return '{} {}'.format(self.first_name, self.last_name).strip()

    def __str__(self):
        return self.name


class RSVP(models.Model):
    """
    One guest's response, submitted through the homepage form. A guest can
    respond for other guests on the list at the same time, which creates an
    RSVP for each of them with submitted_by set to whoever filled in the form.
    """
    guest = models.ForeignKey('Guest', on_delete=models.CASCADE, related_name='rsvps')
    submitted_by = models.ForeignKey('Guest', on_delete=models.CASCADE, related_name='rsvps_submitted')
    is_attending = models.BooleanField()
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return '{} ({})'.format(self.guest.name, 'attending' if self.is_attending else 'not attending')
