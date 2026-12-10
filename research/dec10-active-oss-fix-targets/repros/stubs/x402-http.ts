export const MAX_CONTROL_PLANE_RESPONSE_BYTES = 1_000_000;

export async function readLimitedText(response: Response, _limit: number) {
  return response.text();
}
