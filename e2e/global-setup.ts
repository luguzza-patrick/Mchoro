import { describeTarget, startCompose } from "./lib/compose";

export default async function globalSetup(): Promise<void> {
  console.log(`[e2e] starting ${describeTarget()}`);
  await startCompose();
}
