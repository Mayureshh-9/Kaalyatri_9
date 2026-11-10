import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { Observable, BehaviorSubject, tap } from 'rxjs';
import { environment } from '../../environments/environment';
import { AdminUser } from '../models/destination.model';

export interface AdminLoginResponse {
  status: number;
  message: string;
  access_token: string;
  token_type: string;
  user: AdminUser;
}

@Injectable({ providedIn: 'root' })
export class AdminAuthService {
  private readonly baseUrl = environment.apiBaseUrl;
  private readonly TOKEN_KEY = 'kaalyatri_admin_token';
  private readonly USER_KEY = 'kaalyatri_admin_user';

  private currentAdminSubject = new BehaviorSubject<AdminUser | null>(this.getStoredUser());
  public currentAdmin$ = this.currentAdminSubject.asObservable();

  constructor(
    private http: HttpClient,
    private router: Router
  ) {}

  public get currentAdminValue(): AdminUser | null {
    return this.currentAdminSubject.value;
  }

  public getToken(): string | null {
    return localStorage.getItem(this.TOKEN_KEY);
  }

  public isLoggedIn(): boolean {
    const token = this.getToken();
    const user = this.getStoredUser();
    return !!token && !!user && !!user.isAdmin && !this.isExpired(token);
  }

  private isExpired(token: string): boolean {
    try {
      const payload = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')));
      return typeof payload.exp === 'number' && payload.exp * 1000 <= Date.now();
    } catch {
      return true;
    }
  }

  public login(email: string, password: string): Observable<AdminLoginResponse> {
    return this.http.post<AdminLoginResponse>(`${this.baseUrl}/admin/login`, { email, password }).pipe(
      tap((res) => {
        if (res.status === 1 && res.access_token && res.user) {
          localStorage.setItem(this.TOKEN_KEY, res.access_token);
          localStorage.setItem(this.USER_KEY, JSON.stringify(res.user));
          this.currentAdminSubject.next(res.user);
        }
      })
    );
  }

  public logout(): void {
    localStorage.removeItem(this.TOKEN_KEY);
    localStorage.removeItem(this.USER_KEY);
    this.currentAdminSubject.next(null);
    this.router.navigate(['/admin/login']);
  }

  private getStoredUser(): AdminUser | null {
    const userJson = localStorage.getItem(this.USER_KEY);
    if (!userJson) return null;
    try {
      return JSON.parse(userJson) as AdminUser;
    } catch {
      return null;
    }
  }
}
