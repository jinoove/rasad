/**
 * rasad | رصد — financial terminal color palette
 * Dark-only theme matching the desktop terminal exactly.
 */

const rasadPalette = {
  // Core surfaces
  background: '#0A0B0E',
  foreground: '#C8D3DE',
  card: '#121519',
  cardForeground: '#C8D3DE',

  // Primary brand (gold)
  primary: '#C9A84C',
  primaryForeground: '#0A0B0E',

  // Secondary surfaces
  secondary: '#0E1014',
  secondaryForeground: '#C8D3DE',

  // Muted
  muted: '#0E1014',
  mutedForeground: '#566370',

  // Accent / border
  accent: '#1B2028',
  accentForeground: '#C8D3DE',

  // Destructive
  destructive: '#EF4444',
  destructiveForeground: '#ffffff',

  // Borders
  border: '#1B2028',
  input: '#1B2028',

  // Legacy aliases
  text: '#C8D3DE',
  tint: '#C9A84C',

  // Semantic finance colors
  gold: '#C9A84C',
  green: '#22C55E',
  red: '#EF4444',
  blue: '#3B9EDE',
  volBlue: '#193859',
};

const colors = {
  light: rasadPalette,
  dark: rasadPalette,
  radius: 4,
};

export default colors;
