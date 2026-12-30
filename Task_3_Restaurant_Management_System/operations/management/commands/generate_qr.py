from django.core.management.base import BaseCommand
from operations.models import DiningTable
import qrcode
from pathlib import Path
from django.conf import settings


class Command(BaseCommand):
    help = "Generate QR codes for restaurant tables"

    def handle(self, *args, **kwargs):
        folder = Path(settings.BASE_DIR) / "table_qr"
        folder.mkdir(exist_ok=True)

        for table in DiningTable.objects.filter(active=True):

            url = f"http://10.251.99.48:8000/?table={table.id}"

            qr = qrcode.make(url)
            qr.save(folder / f"table_{table.number}.png")

            self.stdout.write(
                self.style.SUCCESS(
                    f"QR generated for Table {table.number}"
                )
            )