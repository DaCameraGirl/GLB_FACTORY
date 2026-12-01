import {StrictMode} from 'react';
import {createRoot} from 'react-dom/client';
import App from './App.tsx';
import CreatureCollection from './components/CreatureCollection.tsx';
import './index.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    {new URLSearchParams(window.location.search).get('collection') === 'creatures' ? <CreatureCollection /> : <>
      <a href="?collection=creatures" className="fixed right-4 top-4 z-[100] border-2 border-[#141414] bg-[#d6dfd0] px-3 py-2 font-mono text-xs font-bold uppercase shadow-[3px_3px_0_#141414]">Creature Collection</a>
      <App />
    </>}
  </StrictMode>,
);
