export enum Priority {
  Low,
  High,
}

export class Order {
  constructor(private readonly amounts: number[], readonly priority: Priority = Priority.Low) {}

  total(): number {
    return this.amounts.reduce((sum, x) => sum + x, 0);
  }
}

export const defaults = {
  priority: Priority.Low,
};
