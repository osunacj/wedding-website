import csv
import io

from guests.models import Guest


def import_guests(path):
    """
    Import a CSV with a single guest_name column (header row first). The first
    word is the first name and the rest is the last name. Guests already on
    the list are skipped, so re-importing the same file is safe.
    """
    with open(path, newline='', encoding='utf-8-sig') as csvfile:
        for row in csv.DictReader(csvfile):
            name = (row.get('guest_name') or '').strip()
            if not name:
                print('skipping row {}'.format(row))
                continue
            first_name, _, last_name = name.partition(' ')
            Guest.objects.get_or_create(first_name=first_name, last_name=last_name.strip())


def export_guests():
    file = io.StringIO()
    writer = csv.writer(file)
    writer.writerow(['first_name', 'last_name', 'is_attending'])
    for guest in Guest.objects.order_by('first_name', 'last_name'):
        writer.writerow([guest.first_name, guest.last_name, guest.is_attending])
    return file
