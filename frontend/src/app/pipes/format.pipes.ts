import { Pipe, PipeTransform } from '@angular/core';

@Pipe({ name: 'inr' })
export class InrPipe implements PipeTransform {
  transform(value: number | string | null | undefined): string {
    const amount = Number(value);
    if (value === null || value === undefined || value === '' || Number.isNaN(amount)) {
      return '';
    }
    return '₹' + amount.toLocaleString('en-IN', { maximumFractionDigits: 0 });
  }
}

@Pipe({ name: 'tripLength' })
export class TripLengthPipe implements PipeTransform {
  transform(days: number | null | undefined): string {
    if (!days) {
      return '';
    }
    if (days === 1) {
      return '1 Day';
    }
    const nights = days - 1;
    return `${days} Days / ${nights} Night${nights === 1 ? '' : 's'}`;
  }
}

/** Package names are stored as "Kedarnath — Sacred Himalayan Shrine". This splits them for display. */
@Pipe({ name: 'namePart' })
export class NamePartPipe implements PipeTransform {
  transform(name: string | null | undefined, part: 'main' | 'sub' = 'main'): string {
    const [main, ...rest] = (name || '').split(/\s[—–]\s/);
    return part === 'main' ? main.trim() : rest.join(' — ').trim();
  }
}
