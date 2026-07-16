/**
 * rasad | رصد — Terminal dark palette.
 * Matches the web app exactly. App is always dark — both keys are identical.
 */

const palette = {
  background:          '#0A0B0E',
  foreground:          '#C8D3DE',
  card:                '#121519',
  cardForeground:      '#C8D3DE',
  primary:             '#C9A84C',   // gold — brand
  primaryForeground:   '#0A0B0E',
  secondary:           '#1B2028',
  secondaryForeground: '#C8D3DE',
  muted:               '#0E1014',
  mutedForeground:     '#566370',
  accent:              '#C9A84C',
  accentForeground:    '#0A0B0E',
  destructive:         '#EF4444',   // red / down
  destructiveForeground: '#ffffff',
  border:              '#1B2028',
  input:               '#1B2028',
  // Custom market tokens
  green:               '#22C55E',   // up / positive
  blue:                '#3B9EDE',   // volume
  volBlue:             '#193859',   // volume bar fill
  // Legacy
  text:                '#C8D3DE',
  tint:                '#C9A84C',
};

const colors = {
  light: palette,
  dark:  palette,
  radius: 2,
};

export default colors;
