import { Component, ElementRef, forwardRef, HostListener, Input } from '@angular/core';
import { ControlValueAccessor, NG_VALUE_ACCESSOR } from '@angular/forms';

export interface SelectOption {
  value: unknown;
  label: string;
  hint?: string;
  disabled?: boolean;
}

/**
 * A dropdown that looks the same on every browser and device, which a native select cannot.
 * Works with ngModel and reactive forms, and with the keyboard (arrows, Home, End, Enter, Esc, type to jump).
 */
@Component({
  selector: 'app-select',
  templateUrl: './select.component.html',
  styleUrls: ['./select.component.scss'],
  providers: [{ provide: NG_VALUE_ACCESSOR, useExisting: forwardRef(() => SelectComponent), multi: true }],
})
export class SelectComponent implements ControlValueAccessor {
  private static nextId = 0;

  @Input() options: SelectOption[] = [];
  @Input() placeholder = 'Select';
  /** Id of the visible label that names this control. */
  @Input() labelledBy?: string;
  @Input() triggerId?: string;
  /** "boxed" looks like a form input. "bare" has no border, for use inside the search bar. */
  @Input() variant: 'boxed' | 'bare' = 'boxed';
  @Input() invalid = false;

  readonly listId = `select-list-${SelectComponent.nextId++}`;

  value: unknown = null;
  open = false;
  openUp = false;
  disabled = false;
  activeIndex = -1;

  private typed = '';
  private typedAt = 0;
  private onChange: (value: unknown) => void = () => {};
  private onTouched: () => void = () => {};

  constructor(private host: ElementRef<HTMLElement>) {}

  get selected(): SelectOption | undefined {
    return this.options.find((option) => option.value === this.value);
  }

  writeValue(value: unknown): void {
    this.value = value ?? null;
  }

  registerOnChange(fn: (value: unknown) => void): void {
    this.onChange = fn;
  }

  registerOnTouched(fn: () => void): void {
    this.onTouched = fn;
  }

  setDisabledState(disabled: boolean): void {
    this.disabled = disabled;
  }

  toggle(): void {
    if (this.open) {
      this.close();
    } else {
      this.show();
    }
  }

  show(): void {
    if (this.disabled) return;
    const rect = this.host.nativeElement.getBoundingClientRect();
    // Open upwards when there is clearly not enough room below.
    this.openUp = window.innerHeight - rect.bottom < 280 && rect.top > 300;
    this.activeIndex = Math.max(0, this.options.findIndex((option) => option.value === this.value));
    this.open = true;
    this.scrollActiveIntoView();
  }

  close(): void {
    if (this.open) {
      this.open = false;
      this.onTouched();
    }
  }

  choose(option: SelectOption): void {
    if (option.disabled) return;
    this.value = option.value;
    this.onChange(option.value);
    this.close();
    this.host.nativeElement.querySelector('button')?.focus();
  }

  onKeydown(event: KeyboardEvent): void {
    const key = event.key;
    if (!this.open) {
      if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(key)) {
        event.preventDefault();
        this.show();
      }
      return;
    }
    if (key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      this.close();
    } else if (key === 'ArrowDown') {
      event.preventDefault();
      this.move(1);
    } else if (key === 'ArrowUp') {
      event.preventDefault();
      this.move(-1);
    } else if (key === 'Home') {
      event.preventDefault();
      this.activeIndex = -1;
      this.move(1);
    } else if (key === 'End') {
      event.preventDefault();
      this.activeIndex = this.options.length;
      this.move(-1);
    } else if (key === 'Enter' || key === ' ') {
      event.preventDefault();
      const option = this.options[this.activeIndex];
      if (option) this.choose(option);
    } else if (key === 'Tab') {
      this.close();
    } else if (key.length === 1) {
      this.jumpTo(key);
    }
  }

  private move(step: number): void {
    let index = this.activeIndex + step;
    while (index >= 0 && index < this.options.length) {
      if (!this.options[index].disabled) {
        this.activeIndex = index;
        this.scrollActiveIntoView();
        return;
      }
      index += step;
    }
  }

  private jumpTo(character: string): void {
    const now = Date.now();
    this.typed = now - this.typedAt > 700 ? character : this.typed + character;
    this.typedAt = now;
    const match = this.options.findIndex((option) => !option.disabled && option.label.toLowerCase().startsWith(this.typed.toLowerCase()));
    if (match >= 0) {
      this.activeIndex = match;
      this.scrollActiveIntoView();
    }
  }

  private scrollActiveIntoView(): void {
    setTimeout(() => {
      this.host.nativeElement.querySelector('.option.active')?.scrollIntoView({ block: 'nearest' });
    });
  }

  @HostListener('document:click', ['$event'])
  onDocumentClick(event: Event): void {
    if (!this.host.nativeElement.contains(event.target as Node)) {
      this.close();
    }
  }
}
