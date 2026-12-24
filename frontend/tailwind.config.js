/** Shared warm palette: existing evidence views and the public introduction. */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: { extend: {
    fontFamily: { sans: ['Segoe UI', 'Arial', 'sans-serif'], serif: ['Georgia', 'Times New Roman', 'serif'] },
    colors: {
      white: '#fffdf7',
      gray: {50:'#242d27',100:'#2b352e',200:'#3c463d',300:'#56604f',400:'#696f61',500:'#797b6d',600:'#8c8e7d',700:'#c7c5b8',800:'#dfdbcf',900:'#fcfaf4',950:'#f2eee4'},
      cyan: {100:'#2e493b',200:'#365340',300:'#3b5946',400:'#48614c',500:'#435b48',600:'#3a503e',700:'#314634',800:'#8a9a80',900:'#c9d2bd',950:'#e4e8d9'},
      blue: {100:'#dfe5d6',400:'#47614d',500:'#48634e',600:'#3e5744',700:'#314735',900:'#e1e7d8'},
      purple: {400:'#736b55',500:'#8e8163',900:'#e8e2d4'},
      red: {100:'#713f32',200:'#7b4436',300:'#8d4e3a',400:'#9a5843',500:'#ae6b52',600:'#8d533f',700:'#794432',900:'#dec4b3',950:'#f2e5d8'},
      amber: {100:'#725e32',200:'#7c673a',300:'#846d3d',400:'#927c49',500:'#a58b50',900:'#d9cba7',950:'#eee6d2'},
      green: {400:'#49634b',500:'#687c54',600:'#496344',700:'#3b5338'},
      emerald: {400:'#547451',500:'#637d54'},
      orange: {400:'#9b6945',500:'#b58056'}
    }
  } },
  plugins: [],
};
