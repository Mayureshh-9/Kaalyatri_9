import { Component, Input, OnChanges } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ApiService } from '../../services/api.service';

const PHONE_PATTERN = /^\+?[0-9][0-9\-\s()]{6,19}$/;

/** The general enquiry form used on the home, contact and tour pages. */
@Component({
  selector: 'app-enquiry-form',
  template: `
    <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
      <div class="alert alert-success" *ngIf="successMessage" role="status">{{ successMessage }}</div>
      <div class="alert alert-error" *ngIf="errorMessage" role="alert">{{ errorMessage }}</div>

      <div class="honeypot" aria-hidden="true">
        <label>Leave this empty <input tabindex="-1" autocomplete="off" formControlName="website" /></label>
      </div>

      <div class="form-row">
        <div class="field">
          <label [attr.for]="uid + '-name'">Your name</label>
          <input class="input" [id]="uid + '-name'" formControlName="name" autocomplete="name" [class.invalid]="error('name')" />
          <div class="field-error" *ngIf="error('name') as message">{{ message }}</div>
        </div>
        <div class="field">
          <label [attr.for]="uid + '-email'">Email</label>
          <input class="input" [id]="uid + '-email'" type="email" formControlName="email" autocomplete="email" [class.invalid]="error('email')" />
          <div class="field-error" *ngIf="error('email') as message">{{ message }}</div>
        </div>
      </div>

      <div class="form-row">
        <div class="field">
          <label [attr.for]="uid + '-phone'">Phone <span class="optional">(optional)</span></label>
          <input class="input" [id]="uid + '-phone'" type="tel" formControlName="phone" autocomplete="tel" [class.invalid]="error('phone')" />
          <div class="field-error" *ngIf="error('phone') as message">{{ message }}</div>
        </div>
        <div class="field">
          <label [attr.for]="uid + '-subject'">Subject <span class="optional">(optional)</span></label>
          <input class="input" [id]="uid + '-subject'" formControlName="subject" [class.invalid]="error('subject')" />
          <div class="field-error" *ngIf="error('subject') as message">{{ message }}</div>
        </div>
      </div>

      <div class="field">
        <label [attr.for]="uid + '-message'">How can we help?</label>
        <textarea class="input" [id]="uid + '-message'" formControlName="message" rows="4"
          placeholder="Where would you like to go, when, and how many people are travelling?"
          [class.invalid]="error('message')"></textarea>
        <div class="field-error" *ngIf="error('message') as message">{{ message }}</div>
      </div>

      <button class="btn btn-ink" type="submit" [disabled]="submitting">
        {{ submitting ? 'Sending...' : submitLabel }}
      </button>
    </form>
  `,
})
export class EnquiryFormComponent implements OnChanges {
  @Input() destinationId: number | null = null;
  @Input() subject = '';
  @Input() submitLabel = 'Send enquiry';

  private static nextId = 0;
  readonly uid = `enquiry-${EnquiryFormComponent.nextId++}`;

  form: FormGroup;
  submitting = false;
  successMessage = '';
  errorMessage = '';
  serverErrors: Record<string, string> = {};

  constructor(private fb: FormBuilder, private api: ApiService) {
    this.form = this.fb.group({
      name: ['', [Validators.required, Validators.minLength(2)]],
      email: ['', [Validators.required, Validators.email]],
      phone: ['', [Validators.pattern(PHONE_PATTERN)]],
      subject: [''],
      message: ['', [Validators.required, Validators.minLength(10)]],
      website: [''],
    });
  }

  ngOnChanges(): void {
    if (this.subject && !this.form.value.subject) {
      this.form.patchValue({ subject: this.subject });
    }
  }

  error(name: string): string {
    const control = this.form.get(name);
    if (!control) return '';
    if (this.serverErrors[name]) return this.serverErrors[name];
    if (!control.invalid || !(control.touched || control.dirty)) return '';
    const messages: Record<string, string> = {
      name: 'Please enter your name.',
      email: 'Please enter a valid email address.',
      phone: 'Please enter a valid phone number.',
      message: 'Please write at least 10 characters.',
    };
    return messages[name] || 'Please check this field.';
  }

  submit(): void {
    this.successMessage = '';
    this.errorMessage = '';
    this.serverErrors = {};
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.submitting = true;
    this.api.submitContact({
      ...this.form.value,
      enquiryType: this.destinationId ? 'tour' : 'general',
      destinationId: this.destinationId,
    }).subscribe({
      next: (res) => {
        this.submitting = false;
        this.successMessage = res.message || 'Thank you! We will be in touch soon.';
        this.form.reset({ name: '', email: '', phone: '', subject: this.subject, message: '', website: '' });
      },
      error: (err) => {
        this.submitting = false;
        this.serverErrors = err?.error?.fields || {};
        this.errorMessage = err?.error?.error || 'We could not send your enquiry. Please try again.';
      },
    });
  }
}
