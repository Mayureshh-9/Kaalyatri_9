import { HttpErrorResponse, HttpEvent, HttpHandler, HttpInterceptor, HttpRequest } from '@angular/common/http';
import { Injectable, Injector } from '@angular/core';
import { Observable, throwError } from 'rxjs';
import { catchError } from 'rxjs/operators';
import { AdminAuthService } from './admin-auth.service';

/** When a staff session expires, return to the login page instead of leaving screens half-working. */
@Injectable()
export class AuthInterceptor implements HttpInterceptor {
  constructor(private injector: Injector) {}

  intercept(request: HttpRequest<unknown>, next: HttpHandler): Observable<HttpEvent<unknown>> {
    return next.handle(request).pipe(
      catchError((error: HttpErrorResponse) => {
        const isStaffCall = request.url.includes('/admin/') && !request.url.endsWith('/admin/login');
        if (error.status === 401 && isStaffCall) {
          this.injector.get(AdminAuthService).logout();
        }
        return throwError(() => error);
      }),
    );
  }
}
