/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Medical theme palette
        medical: {
          blue: {
            light: '#3A7CA5',
            DEFAULT: '#16425B',
            dark: '#023047',
          },
          gray: {
            light: '#F8F9FA',
            DEFAULT: '#ADB5BD',
            dark: '#495057',
          },
          critical: '#DC2626',
          urgent: '#F59E0B',
          normal: '#10B981',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
