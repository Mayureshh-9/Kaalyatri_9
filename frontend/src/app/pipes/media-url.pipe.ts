import { Pipe, PipeTransform } from '@angular/core';
import { environment } from '../../environments/environment';

const PLACEHOLDER = 'assets/images/placeholder.jpg';
const LOCAL_ORIGIN = /^https?:\/\/(?:localhost|127\.0\.0\.1)(?::\d+)?\//i;
const RESIZABLE = /\.(jpe?g|png|webp)$/i;

const backendBase = (environment.apiBaseUrl || '').replace(/\/api\/?$/, '');

/**
 * Turns a stored media path into a usable URL.
 * With a width, local images go through the server's resizer, which returns a much smaller WebP.
 */
export function resolveMediaUrl(
  url: string | undefined | null,
  fallback: string = PLACEHOLDER,
  width?: number,
): string {
  const value = typeof url === 'string' ? url.trim() : '';
  if (!value) {
    return fallback ? resolveMediaUrl(fallback, '', width) : '';
  }

  const path = value.replace(LOCAL_ORIGIN, '');
  if (/^(https?:|data:|blob:)/i.test(path)) {
    return path;
  }

  const clean = path.replace(/^\.?\/+/, '');
  if (width && clean.startsWith('assets/') && RESIZABLE.test(clean)) {
    return `${backendBase}/media/${clean}?w=${width}`;
  }
  return `${backendBase}/${clean}`;
}

/** For (error) on an image: switches once to the site's own copy of the logo. */
export function useBundledLogo(event: Event): void {
  const image = event.target as HTMLImageElement;
  if (!image.dataset['fallback']) {
    image.dataset['fallback'] = '1';
    image.src = 'assets/logo-mark.jpg';
  }
}

export function resolveSrcset(url: string | undefined | null, widths: number[], fallback: string = PLACEHOLDER): string {
  const value = (url || fallback).trim();
  const path = value.replace(LOCAL_ORIGIN, '').replace(/^\.?\/+/, '');
  if (!path.startsWith('assets/') || !RESIZABLE.test(path)) {
    return '';
  }
  return widths.map((width) => `${resolveMediaUrl(path, '', width)} ${width}w`).join(', ');
}

@Pipe({ name: 'mediaUrl' })
export class MediaUrlPipe implements PipeTransform {
  transform(value: string | undefined | null, fallback?: string, width?: number): string {
    return resolveMediaUrl(value, fallback === undefined ? PLACEHOLDER : fallback, width);
  }
}

@Pipe({ name: 'mediaSrcset' })
export class MediaSrcsetPipe implements PipeTransform {
  transform(value: string | undefined | null, widths: number[] = [480, 800, 1200]): string {
    return resolveSrcset(value, widths);
  }
}
