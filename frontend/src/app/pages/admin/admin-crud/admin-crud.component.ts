import { Component, Input, OnChanges, SimpleChanges } from '@angular/core';
import { Subject } from 'rxjs';
import { debounceTime } from 'rxjs/operators';
import { AdminApiService, ContentResource } from '../../../services/admin-api.service';

export type CrudFieldType = 'text' | 'textarea' | 'number' | 'date' | 'select' | 'checkbox' | 'list' | 'image';

export interface CrudField {
  key: string;
  label: string;
  type: CrudFieldType;
  required?: boolean;
  hint?: string;
  options?: { value: string | number | boolean | null; label: string }[];
  /** Folder for image uploads. */
  folder?: string;
  full?: boolean;
  defaultValue?: unknown;
}

export interface CrudColumn {
  key: string;
  label: string;
  kind?: 'text' | 'image' | 'bool' | 'status' | 'date' | 'money' | 'datetime';
}

export interface CrudFilter {
  param: string;
  label: string;
  options: { value: string; label: string }[];
}

export interface CrudConfig {
  resource: ContentResource;
  singular: string;
  description?: string;
  columns: CrudColumn[];
  fields: CrudField[];
  canCreate?: boolean;
  canDelete?: boolean;
  searchable?: boolean;
  filters?: CrudFilter[];
  /** Extra one-click actions on each row, such as approving a review. */
  rowActions?: { label: string; patch: Record<string, unknown>; showWhen?: (row: any) => boolean }[];
  rowTitle?: (row: any) => string;
}

/** A table with search, a validated edit form and confirmed deletes, driven entirely by its config. */
@Component({
  selector: 'app-admin-crud',
  templateUrl: './admin-crud.component.html',
  styleUrls: ['./admin-crud.component.scss'],
})
export class AdminCrudComponent implements OnChanges {
  @Input() config!: CrudConfig;
  /** Fixed filter applied to every request, such as the selected tour. */
  @Input() scope: Record<string, string | number> = {};

  rows: any[] = [];
  loading = false;
  error = '';
  toast: { text: string; ok: boolean } | null = null;
  private toastTimer?: ReturnType<typeof setTimeout>;

  search = '';
  filterValues: Record<string, string> = {};
  private readonly typing = new Subject<void>();

  editing: Record<string, any> | null = null;
  editingId: number | null = null;
  fieldErrors: Record<string, string> = {};
  formError = '';
  saving = false;
  uploadingKey = '';

  pendingDelete: any = null;
  deleting = false;

  constructor(private api: AdminApiService) {
    this.typing.pipe(debounceTime(300)).subscribe(() => this.load());
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['config'] || changes['scope']) {
      this.load();
    }
  }

  onSearch(): void {
    this.typing.next();
  }

  load(): void {
    this.loading = true;
    this.error = '';
    const params: Record<string, string> = {};
    Object.entries(this.scope).forEach(([key, value]) => (params[key] = String(value)));
    Object.entries(this.filterValues).forEach(([key, value]) => {
      if (value) params[key] = value;
    });
    if (this.search.trim()) params['search'] = this.search.trim();

    this.api.listContent(this.config.resource, params).subscribe({
      next: (res) => {
        this.rows = res.data || [];
        this.loading = false;
      },
      error: (err) => {
        this.loading = false;
        this.error = err?.error?.message || 'Could not load this list.';
      },
    });
  }

  // ---------- Create and edit ----------
  openCreate(): void {
    const values: Record<string, any> = { ...this.scope };
    for (const field of this.config.fields) {
      values[field.key] = field.defaultValue ?? (field.type === 'checkbox' ? false : field.type === 'list' ? '' : null);
    }
    this.editing = values;
    this.editingId = null;
    this.resetFormState();
  }

  openEdit(row: any): void {
    const values: Record<string, any> = {};
    for (const field of this.config.fields) {
      const value = row[field.key];
      values[field.key] = field.type === 'list' ? (value || []).join('\n') : value;
    }
    this.editing = values;
    this.editingId = row.id;
    this.resetFormState();
  }

  closeForm(): void {
    this.editing = null;
    this.editingId = null;
  }

  private resetFormState(): void {
    this.fieldErrors = {};
    this.formError = '';
  }

  uploadImage(field: CrudField, event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file || !this.editing) return;
    this.uploadingKey = field.key;
    this.api.uploadFile(file, (field.folder || 'gallery') as never).subscribe({
      next: (res) => {
        this.uploadingKey = '';
        if (this.editing && res.url) {
          this.editing[field.key] = res.url;
        }
      },
      error: (err) => {
        this.uploadingKey = '';
        this.fieldErrors[field.key] = err?.error?.message || 'That file could not be uploaded.';
      },
    });
    input.value = '';
  }

  save(): void {
    if (!this.editing) return;
    this.resetFormState();

    for (const field of this.config.fields) {
      const value = this.editing[field.key];
      if (field.required && (value === null || value === undefined || value === '')) {
        this.fieldErrors[field.key] = `${field.label} is required.`;
      }
    }
    if (Object.keys(this.fieldErrors).length) {
      this.formError = 'Please fix the highlighted fields.';
      return;
    }

    const payload: Record<string, any> = { ...this.editing };
    this.saving = true;
    const request = this.editingId
      ? this.api.updateContent(this.config.resource, this.editingId, payload)
      : this.api.createContent(this.config.resource, payload);
    request.subscribe({
      next: (res) => {
        this.saving = false;
        this.closeForm();
        this.notify(res.message || `${this.config.singular} saved`, true);
        this.load();
      },
      error: (err) => {
        this.saving = false;
        this.fieldErrors = err?.error?.fields || {};
        this.formError = err?.error?.message || 'This could not be saved.';
      },
    });
  }

  // ---------- Row actions ----------
  runAction(row: any, patch: Record<string, unknown>): void {
    this.api.updateContent(this.config.resource, row.id, patch).subscribe({
      next: (res) => {
        this.notify(res.message || 'Updated', true);
        this.load();
      },
      error: (err) => this.notify(err?.error?.message || 'This could not be updated.', false),
    });
  }

  confirmDelete(row: any): void {
    this.pendingDelete = row;
  }

  cancelDelete(): void {
    this.pendingDelete = null;
  }

  performDelete(): void {
    if (!this.pendingDelete) return;
    this.deleting = true;
    this.api.deleteContent(this.config.resource, this.pendingDelete.id).subscribe({
      next: (res) => {
        this.deleting = false;
        this.pendingDelete = null;
        this.notify(res.message || 'Deleted', true);
        this.load();
      },
      error: (err) => {
        this.deleting = false;
        this.pendingDelete = null;
        this.notify(err?.error?.message || 'This could not be deleted.', false);
      },
    });
  }

  rowTitle(row: any): string {
    if (this.config.rowTitle) return this.config.rowTitle(row);
    return row.name || row.title || row.q || row.caption || `this ${this.config.singular.toLowerCase()}`;
  }

  actionVisible(action: { showWhen?: (row: any) => boolean }, row: any): boolean {
    return action.showWhen ? action.showWhen(row) : true;
  }

  private notify(text: string, ok: boolean): void {
    this.toast = { text, ok };
    if (this.toastTimer) clearTimeout(this.toastTimer);
    this.toastTimer = setTimeout(() => (this.toast = null), 3500);
  }
}
