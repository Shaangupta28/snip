import { api } from "./api";

// These two browser functions turn the server's JSON into what the passkey API needs.
// Every current browser has them, but older TypeScript typings do not, so declare them.
type PasskeyApi = {
  parseCreationOptionsFromJSON(json: unknown): PublicKeyCredentialCreationOptions;
  parseRequestOptionsFromJSON(json: unknown): PublicKeyCredentialRequestOptions;
};
const passkeyApi = () => PublicKeyCredential as unknown as PasskeyApi;

export function passkeysSupported(): boolean {
  return (
    typeof window.PublicKeyCredential !== "undefined" &&
    typeof passkeyApi().parseCreationOptionsFromJSON === "function"
  );
}

/** Same three steps for both flows: ask the server for a challenge, ask the device to answer it, send the answer back. */
export async function passkeyCeremony(kind: "register" | "login", username: string): Promise<string> {
  const { flow_id, options } = await api.ceremonyStart(kind, username);
  let credential: PublicKeyCredential | null;
  try {
    credential =
      kind === "register"
        ? ((await navigator.credentials.create({
            publicKey: passkeyApi().parseCreationOptionsFromJSON(options),
          })) as PublicKeyCredential | null)
        : ((await navigator.credentials.get({
            publicKey: passkeyApi().parseRequestOptionsFromJSON(options),
          })) as PublicKeyCredential | null);
  } catch (err) {
    if (err instanceof DOMException && err.name === "NotAllowedError") {
      throw new Error("The passkey prompt was cancelled or timed out");
    }
    throw err;
  }
  if (!credential) throw new Error("No passkey was returned");
  const result = await api.ceremonyFinish(kind, flow_id, credential.toJSON());
  return result.username;
}
