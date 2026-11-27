import { NgModule } from '@angular/core';
import { BrowserModule } from '@angular/platform-browser';
import { HTTP_INTERCEPTORS, HttpClientModule } from '@angular/common/http';

import { AppRoutingModule } from './app-routing.module';
import { AppComponent } from './app.component';
import { SharedModule } from './shared/shared.module';
import { AuthInterceptor } from './services/auth.interceptor';

import { NavbarComponent } from './components/navbar/navbar.component';
import { FooterComponent } from './components/footer/footer.component';
import { ItineraryComponent } from './components/itinerary/itinerary.component';
import { TourReviewsComponent } from './components/tour-reviews/tour-reviews.component';

import { HomeComponent } from './pages/home/home.component';
import { RegionsComponent } from './pages/regions/regions.component';
import { RegionDetailComponent } from './pages/region-detail/region-detail.component';
import { ToursComponent } from './pages/tours/tours.component';
import { TourDetailComponent } from './pages/tour-detail/tour-detail.component';
import { BookingComponent } from './pages/booking/booking.component';
import { PaymentStatusComponent } from './pages/payment-status/payment-status.component';
import { AboutComponent } from './pages/about/about.component';
import { ContactComponent } from './pages/contact/contact.component';
import { PolicyComponent } from './pages/policy/policy.component';
import { NotFoundComponent } from './pages/not-found/not-found.component';

@NgModule({
  declarations: [
    AppComponent,
    NavbarComponent,
    FooterComponent,
    ItineraryComponent,
    TourReviewsComponent,
    HomeComponent,
    RegionsComponent,
    RegionDetailComponent,
    ToursComponent,
    TourDetailComponent,
    BookingComponent,
    PaymentStatusComponent,
    AboutComponent,
    ContactComponent,
    PolicyComponent,
    NotFoundComponent,
  ],
  imports: [BrowserModule, HttpClientModule, SharedModule, AppRoutingModule],
  providers: [{ provide: HTTP_INTERCEPTORS, useClass: AuthInterceptor, multi: true }],
  bootstrap: [AppComponent],
})
export class AppModule {}
