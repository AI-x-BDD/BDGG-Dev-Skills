import { App } from "./app/app";
import { EmailNotifier } from "./channels/email";
import { SmsNotifier } from "./channels/sms";
import { Order } from "./core/order";

export function main(): void {
  new App([new EmailNotifier(), new SmsNotifier()]).run(new Order([1, 2]));
}
