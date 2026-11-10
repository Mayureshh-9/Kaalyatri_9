import { Component, Input, OnChanges } from '@angular/core';
import { environment } from '../../../../environments/environment';
import { HttpClient } from '@angular/common/http';
import { AdminApiService } from '../../../services/admin-api.service';

export interface SettingsField {
  key: string;
  label: string;
  type?: 'text' | 'textarea' | 'image';
  hint?: string;
}

export interface SettingsRepeater {
  key: string;
  label: string;
  addLabel: string;
  itemFields: SettingsField[];
}

export interface SettingsSection {
  title: string;
  fields?: SettingsField[];
  repeater?: SettingsRepeater;
}

/** Edits one site_settings row. Fields it does not know about are kept when saving. */
@Component({
  selector: 'app-admin-settings-form',
  template: `
    <div class="settings">
      <div class="settings-toast" *ngIf="toast" [class.bad]="!toast.ok" role="status">{{ toast.text }}</div>
      <p class="loading" *ngIf="loading">Loading...</p>
      <form *ngIf="!loading" (ngSubmit)="save()" novalidate>
        <section class="settings-card" *ngFor="let section of sections">
          <h3>{{ section.title }}</h3>
          <div class="field" *ngFor="let field of section.fields || []">
            <label [attr.for]="settingKey + field.key">{{ field.label }}</label>
            <textarea *ngIf="field.type === 'textarea'" [id]="settingKey + field.key" [name]="field.key" rows="3" [(ngModel)]="values[field.key]"></textarea>
            <input *ngIf="field.type !== 'textarea'" [id]="settingKey + field.key" [name]="field.key" [(ngModel)]="values[field.key]" />
            <small *ngIf="field.hint">{{ field.hint }}</small>
          </div>

          <ng-container *ngIf="section.repeater as repeater">
            <div class="repeat-item" *ngFor="let item of items(repeater.key); let i = index">
              <div class="field" *ngFor="let field of repeater.itemFields">
                <label [attr.for]="settingKey + repeater.key + i + field.key">{{ field.label }}</label>
                <textarea *ngIf="field.type === 'textarea'" [id]="settingKey + repeater.key + i + field.key" [name]="repeater.key + i + field.key" [rows]="repeater.key === 'pages' ? 10 : 2" [(ngModel)]="item[field.key]"></textarea>
                <input *ngIf="field.type !== 'textarea'" [id]="settingKey + repeater.key + i + field.key" [name]="repeater.key + i + field.key" [(ngModel)]="item[field.key]" />
                <small *ngIf="field.hint">{{ field.hint }}</small>
              </div>
              <button type="button" class="link danger" (click)="removeItem(repeater.key, i)">Remove</button>
            </div>
            <button type="button" class="secondary" (click)="addItem(repeater.key)">+ {{ repeater.addLabel }}</button>
          </ng-container>
        </section>

        <div class="save-bar">
          <button type="submit" class="primary" [disabled]="saving">{{ saving ? 'Saving...' : 'Save changes' }}</button>
        </div>
      </form>
    </div>
  `,
  styles: [`
    .settings { color: #e5e7eb; }
    .loading { color: #9aa3b2; }
    .settings-card { margin-bottom: 18px; padding: 20px; background: #151821; border: 1px solid #2a2f3a; border-radius: 12px; }
    h3 { margin: 0 0 14px; color: #e5e7eb; font-family: inherit; font-size: 1.05rem; font-weight: 600; }
    .field { margin-bottom: 14px; }
    label { display: block; margin-bottom: 5px; font-size: 0.875rem; font-weight: 500; }
    input, textarea { width: 100%; padding: 9px 12px; background: #1c2029; border: 1px solid #2a2f3a; border-radius: 8px; color: #e5e7eb; font: inherit; }
    input:focus, textarea:focus { outline: none; border-color: #f5c542; }
    small { display: block; margin-top: 4px; color: #9aa3b2; font-size: 0.8rem; }
    .repeat-item { margin-bottom: 12px; padding: 14px; background: #101218; border: 1px solid #2a2f3a; border-radius: 10px; }
    .link { padding: 0; background: none; border: 0; cursor: pointer; font: inherit; font-size: 0.875rem; text-decoration: underline; }
    .danger { color: #f87171; }
    .secondary, .primary { min-height: 40px; padding: 8px 18px; border-radius: 8px; font: inherit; font-weight: 600; cursor: pointer; }
    .secondary { background: #1c2029; border: 1px solid #2a2f3a; color: #e5e7eb; }
    .primary { background: #f5c542; border: 1px solid #f5c542; color: #15120e; }
    .primary[disabled] { opacity: 0.6; }
    .save-bar { position: sticky; bottom: 0; padding: 12px 0; background: linear-gradient(transparent, #0c0e14 40%); text-align: right; }
    .settings-toast { position: fixed; top: 22px; right: 24px; z-index: 1100; padding: 11px 18px; background: #064e3b; border: 1px solid #10b981; border-radius: 10px; color: #ecfdf5; }
    .settings-toast.bad { background: #7f1d1d; border-color: #f87171; color: #fef2f2; }
  `],
})
export class AdminSettingsFormComponent implements OnChanges {
  @Input() settingKey!: string;
  @Input() sections: SettingsSection[] = [];

  values: Record<string, any> = {};
  loading = true;
  saving = false;
  toast: { text: string; ok: boolean } | null = null;

  constructor(private http: HttpClient, private api: AdminApiService) {}

  ngOnChanges(): void {
    this.loading = true;
    this.http.get<{ data: Record<string, any> }>(`${environment.apiBaseUrl}/settings/${this.settingKey}`).subscribe({
      next: (res) => {
        this.values = res.data || {};
        this.loading = false;
      },
      error: () => {
        this.loading = false;
        this.show('These settings could not be loaded.', false);
      },
    });
  }

  items(key: string): Record<string, string>[] {
    if (!Array.isArray(this.values[key])) {
      this.values[key] = [];
    }
    return this.values[key];
  }

  addItem(key: string): void {
    this.items(key).push({});
  }

  removeItem(key: string, index: number): void {
    this.items(key).splice(index, 1);
  }

  save(): void {
    this.saving = true;
    this.api.updateSiteSetting(this.settingKey as 'homepage', this.values).subscribe({
      next: () => {
        this.saving = false;
        this.show('Saved. The website now shows these changes.', true);
      },
      error: (err) => {
        this.saving = false;
        this.show(err?.error?.message || 'These settings could not be saved.', false);
      },
    });
  }

  private show(text: string, ok: boolean): void {
    this.toast = { text, ok };
    setTimeout(() => (this.toast = null), 3500);
  }
}
