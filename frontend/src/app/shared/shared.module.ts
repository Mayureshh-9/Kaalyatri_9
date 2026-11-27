import { CommonModule } from '@angular/common';
import { NgModule } from '@angular/core';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { RouterModule } from '@angular/router';

import { RevealDirective } from '../components/reveal.directive';
import { IconComponent } from '../components/icon/icon.component';
import { SelectComponent } from '../components/select/select.component';
import { CountUpDirective } from '../components/count-up.directive';
import { CoverflowCarouselComponent } from '../components/coverflow-carousel/coverflow-carousel.component';
import { TourCardComponent } from '../components/tour-card/tour-card.component';
import { RegionCardComponent } from '../components/region-card/region-card.component';
import { GalleryComponent } from '../components/gallery/gallery.component';
import { EnquiryFormComponent } from '../components/enquiry-form/enquiry-form.component';
import { MediaSrcsetPipe, MediaUrlPipe } from '../pipes/media-url.pipe';
import { InrPipe, NamePartPipe, TripLengthPipe } from '../pipes/format.pipes';

const SHARED = [
  RevealDirective,
  IconComponent,
  SelectComponent,
  CountUpDirective,
  CoverflowCarouselComponent,
  TourCardComponent,
  RegionCardComponent,
  GalleryComponent,
  EnquiryFormComponent,
  MediaUrlPipe,
  MediaSrcsetPipe,
  InrPipe,
  NamePartPipe,
  TripLengthPipe,
];

@NgModule({
  declarations: SHARED,
  imports: [CommonModule, FormsModule, ReactiveFormsModule, RouterModule],
  exports: [...SHARED, CommonModule, FormsModule, ReactiveFormsModule, RouterModule],
})
export class SharedModule {}
