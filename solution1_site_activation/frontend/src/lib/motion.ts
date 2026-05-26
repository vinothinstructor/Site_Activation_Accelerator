// Locked design tokens — use these everywhere instead of raw magic numbers.

export const easing = {
  enter:    [0.16, 1, 0.3, 1]    as const,  // snappy into final position
  exit:     [0.7, 0, 0.84, 0]    as const,  // soft deceleration on out
  emphasis: [0.34, 1.56, 0.64, 1] as const, // spring overshoot for emphasis
  standard: [0.4, 0, 0.2, 1]     as const,  // default non-emphasis transitions
}

export const duration = {
  micro:   0.15,  // hover states, button press
  short:   0.3,   // small element entrances/exits
  medium:  0.5,   // drawer open/close, modal entries
  long:    0.8,   // count-up animations, large reveals
  ambient: 1.2,   // background transitions
}
