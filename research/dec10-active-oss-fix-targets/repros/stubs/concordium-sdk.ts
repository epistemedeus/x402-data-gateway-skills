export const AccountAddress = {
  fromBase58(address: string) {
    return {
      toString() {
        return address;
      },
    };
  },
};

export function buildBasicAccountSigner(_key: string) {
  return { kind: "stub-signer" };
}

export const TransactionHash = {
  fromHexString(hex: string) {
    return { hex };
  },
};

export const CcdAmount = {};
export const AccountInfo = {};
export const Token = {};
export const TokenId = {};
export type AccountSigner = { kind: string };
