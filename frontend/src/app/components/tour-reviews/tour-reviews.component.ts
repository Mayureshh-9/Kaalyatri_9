import { Component, Input } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ApiService } from '../../services/api.service';
import { Review } from '../../models/destination.model';

@Component({
  selector: 'app-tour-reviews',
  styles: [`
    .list { display: grid; gap: 14px; margin-bottom: 28px; }
    .review { padding: 18px 20px; background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); }
    .head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 6px; }
    .head strong { color: var(--ink); }
    .rating { display: inline-flex; align-items: center; gap: 4px; color: var(--gold-text); font-weight: 600; font-size: 0.92rem; }
    .review p { margin: 0; }
    .none { color: var(--muted); }
    details { padding: 16px 20px; background: var(--sand); border-radius: var(--radius); }
    summary { color: var(--ink); font-weight: 600; cursor: pointer; }
    form { margin-top: 16px; }
    .rating-input { display: flex; gap: 6px; }
    .rating-input button { min-width: 44px; min-height: 44px; background: var(--surface); border: 1.5px solid var(--line); border-radius: var(--radius-sm); color: var(--ink); font-weight: 600; }
    .rating-input button.active { background: var(--night); border-color: var(--ink); color: var(--gold-bright); }
  `],
  template: `
    <div class="list" *ngIf="reviews.length; else none">
      <article class="review" *ngFor="let review of reviews">
        <div class="head">
          <strong>{{ review.user_name }}</strong>
          <span class="rating" [attr.aria-label]="review.rating + ' out of 5'"><app-icon name="star" size="15"></app-icon>{{ review.rating }}/5</span>
        </div>
        <p>{{ review.comment }}</p>
      </article>
    </div>
    <ng-template #none><p class="none">There are no reviews for this tour yet.</p></ng-template>

    <details>
      <summary>Travelled with us? Write a review</summary>
      <div class="alert alert-success" *ngIf="successMessage" role="status" style="margin-top: 14px">{{ successMessage }}</div>
      <form *ngIf="!successMessage" [formGroup]="form" (ngSubmit)="submit()" novalidate>
        <div class="alert alert-error" *ngIf="errorMessage" role="alert">{{ errorMessage }}</div>
        <div class="honeypot" aria-hidden="true"><label>Leave this empty <input tabindex="-1" autocomplete="off" formControlName="website" /></label></div>

        <div class="field">
          <label for="review-name">Your name</label>
          <input class="input" id="review-name" formControlName="user_name" autocomplete="name" />
          <div class="field-error" *ngIf="showError('user_name')">Please enter your name.</div>
        </div>
        <div class="field">
          <span class="field-label" id="review-rating">Your rating</span>
          <div class="rating-input" role="group" aria-labelledby="review-rating">
            <button type="button" *ngFor="let value of [1, 2, 3, 4, 5]" [class.active]="form.value.rating === value" [attr.aria-pressed]="form.value.rating === value" [attr.aria-label]="value + ' out of 5'" (click)="form.patchValue({ rating: value })">{{ value }}</button>
          </div>
        </div>
        <div class="field">
          <label for="review-comment">Your review</label>
          <textarea class="input" id="review-comment" formControlName="comment" rows="4"></textarea>
          <div class="field-error" *ngIf="showError('comment')">Please write at least 10 characters.</div>
        </div>
        <button class="btn btn-ink" type="submit" [disabled]="submitting">{{ submitting ? 'Sending...' : 'Submit review' }}</button>
        <p class="field-hint">Reviews appear on the site after our team has checked them.</p>
      </form>
    </details>
  `,
})
export class TourReviewsComponent {
  @Input() tourId!: number;
  @Input() reviews: Review[] = [];

  form: FormGroup;
  submitting = false;
  successMessage = '';
  errorMessage = '';

  constructor(private fb: FormBuilder, private api: ApiService) {
    this.form = this.fb.group({
      user_name: ['', [Validators.required, Validators.minLength(2)]],
      rating: [5, [Validators.required]],
      comment: ['', [Validators.required, Validators.minLength(10)]],
      website: [''],
    });
  }

  showError(name: string): boolean {
    const control = this.form.get(name);
    return !!control && control.invalid && (control.touched || control.dirty);
  }

  submit(): void {
    this.errorMessage = '';
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.submitting = true;
    this.api.createReview({ ...this.form.value, destination_id: this.tourId }).subscribe({
      next: (res) => {
        this.submitting = false;
        this.successMessage = res.message || 'Thank you! Your review will appear once it has been approved.';
      },
      error: (err) => {
        this.submitting = false;
        this.errorMessage = err?.error?.error || 'We could not send your review. Please try again.';
      },
    });
  }
}
