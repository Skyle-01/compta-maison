/** True in the tablet build (`npm run build:tablet`); the value is inlined at build time, so on the
 *  web target the tablet-only code behind it is dropped. */
export const IS_TABLET = process.env.NEXT_PUBLIC_COMPTA_TARGET === "tablet";
