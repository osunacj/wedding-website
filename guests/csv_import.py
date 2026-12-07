import csv
import io

from guests.models import Guest


def import_guests(path):
    """
    Import a UTF-8 CSV with first_name and last_name columns (header row
    first; last_name may be empty). Guests already on the list are skipped,
    so re-importing the same file is safe.
    """
    with open(path, newline='', encoding='utf-8-sig') as csvfile:
        for row in csv.DictReader(csvfile):
            first_name = (row.get('first_name') or '').strip()
            if not first_name:
                print('skipping row {}'.format(row))
                continue
            Guest.objects.get_or_create(first_name=first_name, last_name=(row.get('last_name') or '').strip())


def export_guests():
    file = io.StringIO()
    writer = csv.writer(file)
    writer.writerow(['first_name', 'last_name', 'is_attending'])
    for guest in Guest.objects.order_by('first_name', 'last_name'):
        writer.writerow([guest.first_name, guest.last_name, guest.is_attending])
    return file
