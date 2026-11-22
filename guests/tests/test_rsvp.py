from django.test import TestCase, override_settings
from django.urls import reverse

from guests.forms import RSVPForm
from guests.models import Guest, RSVP


@override_settings(ALLOWED_HOSTS=['*'])
class GuestSearchTest(TestCase):

    def setUp(self):
        Guest.objects.create(first_name='Ned', last_name='Stark')
        Guest.objects.create(first_name='José', last_name='Núñez')

    def search(self, q):
        response = self.client.get(reverse('rsvp-guest-search'), {'q': q})
        return [r['name'] for r in response.json()['results']]

    def test_matches_word_prefixes(self):
        self.assertEqual(self.search('ned st'), ['Ned Stark'])
        self.assertEqual(self.search('stark'), ['Ned Stark'])

    def test_ignores_accents_and_case(self):
        self.assertEqual(self.search('JOSE nun'), ['José Núñez'])

    def test_does_not_match_mid_word(self):
        self.assertEqual(self.search('tark'), [])

    def test_requires_minimum_length(self):
        self.assertEqual(self.search('n'), [])

    def test_flags_guests_who_already_responded(self):
        Guest.objects.filter(first_name='Ned').update(is_attending=False)
        response = self.client.get(reverse('rsvp-guest-search'), {'q': 'ned'})
        self.assertEqual(response.json()['results'], [{'id': Guest.objects.get(first_name='Ned').pk, 'name': 'Ned Stark', 'responded': True}])
        response = self.client.get(reverse('rsvp-guest-search'), {'q': 'jose'})
        self.assertFalse(response.json()['results'][0]['responded'])

    def test_guest_without_last_name(self):
        Guest.objects.create(first_name='Hodor')
        self.assertEqual(self.search('hodor'), ['Hodor'])


@override_settings(ALLOWED_HOSTS=['*'])
class RSVPFormTest(TestCase):

    def setUp(self):
        self.catelyn = Guest.objects.create(first_name='Catelyn', last_name='Stark')
        self.ned = Guest.objects.create(first_name='Ned', last_name='Stark')
        self.tyrion = Guest.objects.create(first_name='Tyrion', last_name='Lannister')

    def data(self, **overrides):
        data = {'guest': self.catelyn.pk, 'is_attending': 'yes'}
        data.update(overrides)
        return data

    def attending(self):
        return dict(Guest.objects.values_list('first_name', 'is_attending'))

    def test_saves_rsvp_for_guest(self):
        form = RSVPForm(self.data())
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        rsvp = RSVP.objects.get()
        self.assertEqual((rsvp.guest, rsvp.submitted_by, rsvp.is_attending), (self.catelyn, self.catelyn, True))
        self.assertEqual(self.attending(), {'Catelyn': True, 'Ned': None, 'Tyrion': None})

    def test_creates_an_rsvp_per_guest_responded_for(self):
        form = RSVPForm(self.data(guests=[self.ned.pk, self.tyrion.pk]))
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        rsvps = RSVP.objects.all()
        self.assertEqual({r.guest for r in rsvps}, {self.catelyn, self.ned, self.tyrion})
        self.assertEqual({r.submitted_by for r in rsvps}, {self.catelyn})
        self.assertEqual(self.attending(), {'Catelyn': True, 'Ned': True, 'Tyrion': True})

    def test_decline_applies_to_everyone_selected(self):
        form = RSVPForm(self.data(is_attending='no', guests=[self.ned.pk]))
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.assertEqual(self.attending(), {'Catelyn': False, 'Ned': False, 'Tyrion': None})

    def test_including_yourself_in_guests_creates_one_rsvp(self):
        form = RSVPForm(self.data(guests=[self.catelyn.pk]))
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.assertEqual(RSVP.objects.count(), 1)

    def test_requires_guest(self):
        form = RSVPForm(self.data(guest=''))
        self.assertFalse(form.is_valid())
        self.assertIn('guest', form.errors)

    def test_rejects_guest_not_on_list(self):
        form = RSVPForm(self.data(guest='999'))
        self.assertFalse(form.is_valid())
        self.assertIn('guest', form.errors)

    def test_other_guests_rerendered(self):
        form = RSVPForm(self.data(guests=[self.ned.pk]))
        self.assertEqual(form.other_guests, [self.ned])

    def test_homepage_post_creates_rsvps(self):
        response = self.client.post(reverse('home'), self.data(guests=[self.ned.pk]))
        self.assertRedirects(response, reverse('home') + '?rsvp=submitted#rsvp', fetch_redirect_response=False)
        self.assertEqual({r.guest for r in RSVP.objects.all()}, {self.catelyn, self.ned})
