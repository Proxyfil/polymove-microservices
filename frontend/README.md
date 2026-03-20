# PolyMove Frontend

Modern SvelteKit frontend application for the PolyMove internship platform.

## Features

### 1. 🌍 Offers Explorer
- Browse all available internship offers
- Filter by city and domain
- View city intelligence scores (safety, economy, quality of life, culture)
- See latest news for each city
- Beautiful card-based UI with hover effects

### 2. 👤 Student Dashboard
- Simple student login (enter student ID)
- View personalized profile
- Get AI-powered offer recommendations based on student's domain
- Sort recommendations by different city scores
- Persistent login with localStorage

### 3. 📝 Internship Application
- One-click application to internships
- Real-time approval/rejection status
- Domain matching validation
- Visual feedback for application results

## Technology Stack

- **Framework**: SvelteKit 2.0
- **Styling**: Custom CSS with CSS variables
- **Build Tool**: Vite 5.0
- **API Proxy**: Built-in Vite proxy to backend

## Quick Start

### Installation

```bash
cd frontend
npm install
```

### Development

```bash
npm run dev
```

The app will be available at `http://localhost:5173`

### Production Build

```bash
npm run build
npm run preview
```

## Project Structure

```
frontend/
├── src/
│   ├── routes/
│   │   ├── +layout.svelte          # Main layout with navigation
│   │   ├── +page.svelte            # Offers Explorer page
│   │   └── dashboard/
│   │       └── +page.svelte        # Student Dashboard page
│   ├── lib/
│   │   └── components/
│   │       ├── Filters.svelte       # Filter controls
│   │       ├── OfferCard.svelte     # Offer display card
│   │       ├── CityScores.svelte    # City scores visualization
│   │       ├── CityNews.svelte      # City news display
│   │       ├── StudentLogin.svelte  # Login form
│   │       └── RecommendedOffers.svelte  # Personalized offers
│   ├── app.html                    # HTML template
│   └── app.css                     # Global styles
├── package.json
├── svelte.config.js
└── vite.config.js
```

## API Integration

The frontend communicates with the Polytech API Gateway through a Vite proxy:

- `/api/*` → `http://localhost:8080/*`

### API Endpoints Used

- `GET /offer` - Fetch all offers with filters
- `GET /students/:id/recommended-offers` - Get personalized recommendations
- `GET /student/:id` - Get student profile
- `POST /internship` - Apply for internship

## Features in Detail

### Offers Explorer
- **Real-time filtering**: Filters update results instantly
- **City Intelligence**: Visual progress bars for 4 score categories
- **Latest News**: Display up to 3 recent news items per city
- **Responsive grid**: Adapts to different screen sizes

### Student Dashboard
- **Persistent login**: Student ID saved in localStorage
- **Smart recommendations**: Only shows offers matching student's domain
- **Flexible sorting**: Sort by safety, economy, quality of life, or culture
- **Adjustable limit**: Choose how many offers to display

### Internship Application
- **One-click apply**: Simple application process
- **Instant feedback**: Immediate approval/rejection notification
- **Domain validation**: Backend validates student domain matches offer
- **Visual results**: Color-coded success/rejection messages

## Design System

### Colors
- Primary: Indigo (#4f46e5)
- Success: Green (#10b981)
- Danger: Red (#ef4444)
- Warning: Amber (#f59e0b)

### Components
- Cards with hover effects
- Progress bars for scores
- Badges for tags and categories
- Responsive grid layouts

## Browser Support

- Chrome/Edge (latest)
- Firefox (latest)
- Safari (latest)

## Notes

- The API proxy is configured in `vite.config.js`
- Student authentication is simplified (ID-based)
- All data is fetched from the Polytech API Gateway
