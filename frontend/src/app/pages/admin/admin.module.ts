import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';

import { AdminGuard } from '../../guards/admin.guard';
import { SharedModule } from '../../shared/shared.module';
import { AdminCrudComponent } from './admin-crud/admin-crud.component';
import { AdminDashboardComponent } from './admin-dashboard/admin-dashboard.component';
import { AdminLoginComponent } from './admin-login/admin-login.component';
import { AdminSettingsFormComponent } from './admin-settings-form/admin-settings-form.component';
import { ItineraryConverterComponent } from './itinerary-converter/itinerary-converter.component';

const routes: Routes = [
  { path: 'login', component: AdminLoginComponent },
  { path: 'itinerary-converter', component: ItineraryConverterComponent, canActivate: [AdminGuard] },
  { path: '', component: AdminDashboardComponent, canActivate: [AdminGuard] },
];

/** Loaded on demand, so website visitors never download the admin panel. */
@NgModule({
  declarations: [
    AdminLoginComponent,
    AdminDashboardComponent,
    ItineraryConverterComponent,
    AdminCrudComponent,
    AdminSettingsFormComponent,
  ],
  imports: [SharedModule, RouterModule.forChild(routes)],
})
export class AdminModule {}
