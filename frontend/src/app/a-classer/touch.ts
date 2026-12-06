/** Makes a small text button a 44 px tall tap target on a touch screen (coarse pointer); no effect with a mouse. */
export const TOUCH_BUTTON = "pointer-coarse:inline-flex pointer-coarse:min-h-11 pointer-coarse:items-center pointer-coarse:px-2";

/** A 44 px tap area around a checkbox or a radio button (the label carries the tap); the box itself stays small with a mouse. */
export const TICK_AREA = "inline-flex items-center justify-center pointer-coarse:size-11 pointer-coarse:[&>input]:size-5";
