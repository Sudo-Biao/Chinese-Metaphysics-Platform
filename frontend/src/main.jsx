import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import CatalogueNotice from './i18n/CatalogueNotice'
import './index.css'
import './components/Layout/Layout.css'
import './pages/pages.css'
import './styles/design-upgrade.css'
import './styles/stone-seal-header.css'
import './styles/design-plates.css'
import './styles/workbench-reading-scale.css'

ReactDOM.createRoot(document.getElementById('root')).render(<><CatalogueNotice/><App /></>)
