# exercises/management/commands/import_exercises.py
from django.core.management.base import BaseCommand
import http.client
import json
import time
from exercises.models import Exercise


class Command(BaseCommand):
    help = 'Import exercises from AscendAPI to local database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--muscle',
            type=str,
            help='Import specific muscle group only',
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=500,
            help='Maximum exercises per muscle group',
        )

    def fetch_exercises_for_muscle(self, muscle, max_exercises=500):
        """Fetch all exercises for a specific muscle"""
        all_exercises = []
        offset = 0
        limit = 50
        
        while len(all_exercises) < max_exercises:
            conn = http.client.HTTPSConnection("www.ascendapi.com")
            
            try:
                url = f"/api/v1/muscles/{muscle}/exercises?offset={offset}&limit={limit}"
                self.stdout.write(f"  Fetching: {url}")
                
                conn.request("GET", url)
                res = conn.getresponse()
                
                if res.status == 429:
                    self.stdout.write(self.style.WARNING("  ⚠️  Rate limited! Waiting 60 seconds..."))
                    time.sleep(60)
                    continue
                
                if res.status != 200:
                    self.stdout.write(self.style.ERROR(f"  ❌ API Error: {res.status}"))
                    break
                
                raw_data = res.read()
                data = json.loads(raw_data.decode("utf-8"))
                
                exercises = data.get("data", [])
                if not exercises:
                    self.stdout.write("  ℹ️  No more exercises")
                    break
                
                all_exercises.extend(exercises)
                self.stdout.write(f"  ✓ Fetched {len(exercises)} exercises (total: {len(all_exercises)})")
                
                # Check if there's more data
                metadata = data.get("metadata", {})
                if not metadata.get("nextPage"):
                    self.stdout.write("  ✓ All data fetched for this muscle")
                    break
                
                offset += limit
                
                # Delay to avoid rate limit
                time.sleep(3)
            
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"  ❌ Error: {str(e)}"))
                break
            finally:
                conn.close()
        
        return all_exercises

    def save_exercises(self, exercises):
        """Save exercises to database"""
        created_count = 0
        updated_count = 0
        
        for ex in exercises:
            exercise, created = Exercise.objects.update_or_create(
                exercise_id=ex['exerciseId'],
                defaults={
                    'name': ex['name'],
                    'gif_url': ex['gifUrl'],
                    'target_muscles': ex.get('targetMuscles', []),
                    'body_parts': ex.get('bodyParts', []),
                    'equipments': ex.get('equipments', []),
                    'secondary_muscles': ex.get('secondaryMuscles', []),
                    'instructions': ex.get('instructions', []),
                }
            )
            
            if created:
                created_count += 1
            else:
                updated_count += 1
        
        return created_count, updated_count

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🚀 Starting exercise import...\n'))
        
        # Define muscle groups to fetch
        if options['muscle']:
            muscles = [options['muscle']]
        else:
            muscles = [
                'biceps', 'triceps', 'chest', 'back', 'shoulders', 
                'quads', 'hamstrings', 'calves', 'glutes', 'abs',
                'forearms', 'traps', 'lats', 'middle back', 'lower back'
            ]
        
        total_created = 0
        total_updated = 0
        max_per_muscle = options['limit']
        
        for i, muscle in enumerate(muscles, 1):
            self.stdout.write(self.style.HTTP_INFO(f'\n[{i}/{len(muscles)}] Processing: {muscle.upper()}'))
            self.stdout.write('-' * 60)
            
            # Fetch exercises
            exercises = self.fetch_exercises_for_muscle(muscle, max_per_muscle)
            
            if exercises:
                # Save to database
                created, updated = self.save_exercises(exercises)
                total_created += created
                total_updated += updated
                
                self.stdout.write(self.style.SUCCESS(
                    f'  ✓ Saved: {created} new, {updated} updated'
                ))
            else:
                self.stdout.write(self.style.WARNING(f'  ⚠️  No exercises found for {muscle}'))
            
            # Delay between muscle groups
            if i < len(muscles):
                self.stdout.write('  ⏳ Waiting 5 seconds before next muscle group...')
                time.sleep(5)
        
        # Final summary
        self.stdout.write('\n' + '=' * 60)
        self.stdout.write(self.style.SUCCESS('✅ IMPORT COMPLETED!'))
        self.stdout.write(self.style.SUCCESS(f'   New exercises: {total_created}'))
        self.stdout.write(self.style.SUCCESS(f'   Updated exercises: {total_updated}'))
        self.stdout.write(self.style.SUCCESS(f'   Total in database: {Exercise.objects.count()}'))
        self.stdout.write('=' * 60 + '\n')