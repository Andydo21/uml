import logging
import time
from django.core.management.base import BaseCommand
from django.utils import timezone
from resource_app.kafka_producer import producer
from resource_app.models import ResourceOutboxEvent

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Polls ResourceOutboxEvent table and sends events to Kafka'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Started Outbox Processor for Resource Service'))

        while True:
            try:
                events = ResourceOutboxEvent.objects.filter(processed=False).order_by('created_at')[:100]

                if not events:
                    time.sleep(1)
                    continue

                for event in events:
                    self.stdout.write(f'Processing event {event.id}: {event.event_type}')
                    producer.publish_event(
                        topic='resource_events',
                        event_type=event.event_type,
                        data=event.payload,
                    )
                    event.processed = True
                    event.processed_at = timezone.now()
                    event.save(update_fields=['processed', 'processed_at'])
                    self.stdout.write(self.style.SUCCESS(f'Successfully processed event {event.id}'))

            except Exception as e:
                logger.error(f'Error in Outbox Processor: {e}')
                self.stdout.write(self.style.ERROR(f'Error: {e}'))
                time.sleep(5)
