import { Injectable } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { PaymentCheckout } from '../models/destination.model';
import { ApiService } from './api.service';

const CHECKOUT_SCRIPT = 'https://checkout.razorpay.com/v1/checkout.js';

/**
 * 'paid' only when the server has confirmed the payment. 'pending' means the bank or the webhook has not
 * confirmed yet; the status page keeps checking. 'dismissed' means the customer closed the window.
 */
export type PaymentOutcome = 'paid' | 'pending' | 'dismissed';

interface RazorpaySuccess {
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
}

interface RazorpayInstance {
  open(): void;
}

type RazorpayConstructor = new (options: Record<string, unknown>) => RazorpayInstance;

declare global {
  interface Window {
    Razorpay?: RazorpayConstructor;
  }
}

@Injectable({ providedIn: 'root' })
export class PaymentService {
  private scriptLoad?: Promise<void>;

  constructor(private api: ApiService) {}

  /** Opens Razorpay Checkout for an order from the server, then asks the server to verify the result. */
  async pay(checkout: PaymentCheckout): Promise<PaymentOutcome> {
    await this.loadCheckoutScript();
    const result = await this.collect(checkout);
    if (result === 'dismissed') return 'dismissed';

    try {
      const response = await firstValueFrom(this.api.verifyPayment(result));
      return response.data?.paymentStatus === 'paid' ? 'paid' : 'pending';
    } catch {
      // The webhook may still confirm it, and the status page will show the true state.
      return 'pending';
    }
  }

  private collect(checkout: PaymentCheckout): Promise<RazorpaySuccess | 'dismissed'> {
    return new Promise((resolve) => {
      let settled = false;
      const finish = (value: RazorpaySuccess | 'dismissed') => {
        if (!settled) {
          settled = true;
          resolve(value);
        }
      };
      if (!window.Razorpay) {
        finish('dismissed');
        return;
      }
      const instance = new window.Razorpay({
        key: checkout.keyId,
        amount: checkout.amount,
        currency: checkout.currency,
        name: checkout.name,
        description: checkout.description,
        order_id: checkout.orderId,
        prefill: checkout.prefill,
        theme: { color: '#C9A45C' },
        handler: (response: RazorpaySuccess) => finish(response),
        modal: { ondismiss: () => finish('dismissed'), escape: true },
      });
      instance.open();
    });
  }

  private loadCheckoutScript(): Promise<void> {
    if (window.Razorpay) return Promise.resolve();
    this.scriptLoad ??= new Promise<void>((resolve, reject) => {
      const script = document.createElement('script');
      script.src = CHECKOUT_SCRIPT;
      script.async = true;
      script.onload = () => resolve();
      script.onerror = () => {
        this.scriptLoad = undefined;
        reject(new Error('Razorpay Checkout could not be loaded.'));
      };
      document.head.appendChild(script);
    });
    return this.scriptLoad;
  }
}
