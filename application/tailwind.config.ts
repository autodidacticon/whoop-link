import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // WHOOP Brand Colors
        whoop: {
          black: '#000000',
          white: '#FFFFFF',
          teal: '#00F19F',
          strain: '#0093E7',
          'recovery-blue': '#67AEE6',
          sleep: '#7BA1BB',
          // Recovery colors
          'recovery-high': '#16EC06',
          'recovery-medium': '#FFDE00',
          'recovery-low': '#FF0026',
          // Background gradients
          'bg-start': '#283339',
          'bg-end': '#101518',
        },
      },
      fontFamily: {
        sans: ['Helvetica Neue', 'Helvetica', 'Arial', 'sans-serif'],
        numbers: ['Helvetica Neue', 'Helvetica', 'Arial', 'sans-serif'],
      },
      letterSpacing: {
        'whoop-headline': '0.1em',
      },
      backgroundImage: {
        'whoop-gradient': 'linear-gradient(to bottom, #283339, #101518)',
      },
    },
  },
  plugins: [],
};

export default config;
