import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { SharePage } from './components/SharePage';
import './styles.css';

const shareMatch = window.location.pathname.match(/^\/s\/([^/]+)\/?$/);
let token: string | null = null;

if (shareMatch) {
  try {
    token = decodeURIComponent(shareMatch[1]);
  } catch {
    token = shareMatch[1];
  }
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    {token ? <SharePage token={token} /> : <App />}
  </React.StrictMode>,
);
