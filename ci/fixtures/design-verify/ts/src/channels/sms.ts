import type { Notifier } from "../core/notifier";

export class SmsNotifier implements Notifier {
  notify(message: string): void {
    console.log("sms: " + message);
  }
}
