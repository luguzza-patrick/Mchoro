import { stopCompose } from "./lib/compose";

export default async function globalTeardown(): Promise<void> {
  await stopCompose();
}
