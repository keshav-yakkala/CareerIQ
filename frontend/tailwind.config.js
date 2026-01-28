/** @type {import('tailwindcss').Config} */
module.exports = {
    content: [
        "./src/**/*.{js,ts,jsx,tsx,mdx}",
    ],
    theme: {
        extend: {
            colors: {
                primary: '#00f2ff',
                secondary: '#7000ff',
                accent: '#ff00c8',
            }
        },
    },
    plugins: [],
}
