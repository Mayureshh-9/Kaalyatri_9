import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';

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

const routes: Routes = [
  { path: '', component: HomeComponent, data: { overlayHeader: true } },
  { path: 'destinations', component: RegionsComponent },
  // Also handles old numeric package links such as /destinations/5 by redirecting to the tour page.
  { path: 'destinations/:slug', component: RegionDetailComponent, data: { overlayHeader: true } },
  { path: 'tours', component: ToursComponent },
  { path: 'tours/:slug', component: TourDetailComponent, data: { overlayHeader: true } },
  { path: 'book', component: BookingComponent },
  { path: 'book/:slug', component: BookingComponent },
  { path: 'booking/status/:reference', component: PaymentStatusComponent },
  { path: 'about', component: AboutComponent },
  { path: 'contact', component: ContactComponent },
  { path: 'policies/:slug', component: PolicyComponent },
  { path: 'admin', loadChildren: () => import('./pages/admin/admin.module').then((m) => m.AdminModule) },
  { path: '**', component: NotFoundComponent },
];

@NgModule({
  imports: [RouterModule.forRoot(routes, {
    scrollPositionRestoration: 'enabled',
    anchorScrolling: 'enabled',
    scrollOffset: [0, 90],
  })],
  exports: [RouterModule],
})
export class AppRoutingModule {}
