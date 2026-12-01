import { Notifier } from "../core/notifier";
import { Order } from "../core/order";

export class App {
  constructor(private readonly notifiers: Notifier[]) {}

  run(order: Order): void {
    for (const n of this.notifiers) n.notify(`total ${order.total()}`);
  }
}

export const formatTotal = (order: Order) => `total ${order.total()}`;
