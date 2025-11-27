# myapp/management/commands/import_students.py
import csv
from django.core.management.base import BaseCommand
from app.models import Province

class Command(BaseCommand):
    help = 'Load region from a CSV file'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='The path to the CSV file')

    def handle(self, *args, **kwargs):
        csv_file = kwargs['csv_file']

        with open(csv_file, newline='') as file:
            reader = csv.reader(file)
            next(reader)  # Skip the header row

            for row in reader:
                Province.objects.create(
                    id=row[0],
                    province_name=row[1],
                    region_id_id=row[2],
                )

        self.stdout.write(self.style.SUCCESS('Data imported successfully'))
