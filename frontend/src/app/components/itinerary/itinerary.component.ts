import { ChangeDetectionStrategy, Component, Input } from '@angular/core';
import { TourItinerary } from '../../models/destination.model';

/** Every day and every place is shown in full. Nothing has to be clicked open. */
@Component({
  selector: 'app-itinerary',
  templateUrl: './itinerary.component.html',
  styleUrls: ['./itinerary.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ItineraryComponent {
  @Input() days: TourItinerary[] = [];

  /** Each photo appears once per day. A second spot sharing it is listed as text instead. */
  photoSpots(day: TourItinerary): any[] {
    const seen = new Set<string>();
    return (day.spots || []).filter((spot) => {
      if (!spot.imageUrl || seen.has(spot.imageUrl)) return false;
      seen.add(spot.imageUrl);
      return true;
    });
  }

  textSpots(day: TourItinerary): any[] {
    const shown = this.photoSpots(day);
    return (day.spots || []).filter((spot) => !shown.includes(spot));
  }

  /** Two digits look right beside the large serif numerals. */
  dayLabel(day: TourItinerary): string {
    return String(day.day_number).padStart(2, '0');
  }

  jumpTo(day: TourItinerary): void {
    document.getElementById(`day-${day.day_number}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  imageSizes(count: number, index: number): string {
    if (count === 1) return '100vw';
    if (count === 3 && index === 0) return '(max-width: 760px) 100vw, 60vw';
    if (count === 2) return '(max-width: 760px) 100vw, 50vw';
    return '(max-width: 760px) 100vw, 33vw';
  }
}
