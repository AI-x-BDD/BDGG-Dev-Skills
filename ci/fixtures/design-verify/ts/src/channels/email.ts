import { Notifier } from "../core/notifier";

/* 寄信的通知管道 */
export class EmailNotifier implements Notifier {
  notify(message: string): void {
    console.log(`email: ${message}`);
  }
}
