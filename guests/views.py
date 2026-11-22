import unicodedata

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.http import Http404, HttpResponseRedirect, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from guests import csv_import
from guests.forms import RSVPForm
from guests.models import Guest


def home(request):
    rsvp_submitted = False
    if request.method == 'POST':
        rsvp_form = RSVPForm(request.POST)
        if rsvp_form.is_valid():
            rsvp_form.save()
            # redirect so a page refresh doesn't resubmit the form
            return HttpResponseRedirect(reverse('home') + '?rsvp=submitted#rsvp')
    else:
        rsvp_form = RSVPForm()
        rsvp_submitted = request.GET.get('rsvp') == 'submitted'
    return render(request, 'home.html', context={
        'support_email': settings.DEFAULT_WEDDING_REPLY_EMAIL,
        'website_url': settings.WEDDING_WEBSITE_URL,
        'couple_name': settings.BRIDE_AND_GROOM,
        'wedding_location': settings.WEDDING_LOCATION,
        'wedding_date': settings.WEDDING_DATE,
        'rsvp_form': rsvp_form,
        'rsvp_submitted': rsvp_submitted,
        'gift_accounts': settings.GIFT_ACCOUNTS,
    })



@never_cache
def gift_account(request, index):
    # Bank details are kept out of the homepage HTML (which only shows masked
    # placeholders) and fetched per account when a visitor clicks the eye icon.
    try:
        account = settings.GIFT_ACCOUNTS[index]
    except IndexError:
        raise Http404
    response = JsonResponse({'values': [value for label, value in account['details']]})
    response['X-Robots-Tag'] = 'noindex, nofollow'
    return response

def _normalize(text):
    # Lowercase and strip accents so "jose" finds "José".
    decomposed = unicodedata.normalize('NFKD', text or '')
    return ''.join(c for c in decomposed if not unicodedata.combining(c)).lower()


# Keep the lookup from being usable to page through the whole guest list.
GUEST_SEARCH_MIN_LENGTH = 2
GUEST_SEARCH_MAX_RESULTS = 8


@never_cache
def guest_search(request):
    # Backs the name lookups on the RSVP form. A guest matches when every word
    # typed is the start of some word in their name. `responded` lets the form
    # tell a guest they've already RSVP'd.
    terms = _normalize(request.GET.get('q', '')).split()
    if sum(len(t) for t in terms) < GUEST_SEARCH_MIN_LENGTH:
        return JsonResponse({'results': []})
    results = []
    for guest in Guest.objects.order_by('first_name', 'last_name'):
        words = _normalize(guest.name).split()
        if all(any(w.startswith(t) for w in words) for t in terms):
            results.append({'id': guest.pk, 'name': guest.name, 'responded': guest.is_attending is not None})
            if len(results) == GUEST_SEARCH_MAX_RESULTS:
                break
    response = JsonResponse({'results': results})
    response['X-Robots-Tag'] = 'noindex, nofollow'
    return response


@login_required
def export_guests(request):
    export = csv_import.export_guests()
    response = HttpResponse(export.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename=all-guests.csv'
    return response


@login_required
def dashboard(request):
    guests = Guest.objects.order_by('first_name', 'last_name')
    return render(request, 'guests/dashboard.html', context={
        'couple_name': settings.BRIDE_AND_GROOM,
        'website_url': settings.WEDDING_WEBSITE_URL,
        'total_guests': guests.count(),
        'attending': guests.filter(is_attending=True),
        'not_coming': guests.filter(is_attending=False),
        'pending': guests.filter(is_attending=None),
    })
