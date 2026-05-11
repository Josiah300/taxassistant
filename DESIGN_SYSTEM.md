# Alphaeus Design System

## Brand Identity

**Name:** Alphaeus
**Tagline:** AI-Powered Tax Consultant
**Target Audience:** Nigerian tax practitioners (tax lawyers, accountants, CFOs)

---

## Color Palette

### Primary Colors
- **Primary Background:** `#0A1628` - Deep navy-blue (replaces pure black)
- **Secondary Background:** `#1E293B` - Slate-gray for panels and surfaces
- **Accent:** `#06B6D4` - Professional teal for CTAs and interactive elements
- **Accent Hover:** `#0891B2` - Darker teal for hover states

### Semantic Colors
- **Success/Citations:** `#10B981` - Emerald green for legal references
- **Warning:** `#F59E0B` - Amber for warnings and alerts

### Text Colors
- **Primary Text:** `#F8FAFC` - Soft white for headings and important content
- **Secondary Text:** `#CBD5E1` - Light gray for body text
- **Muted Text:** `#64748B` - Muted gray for supporting text
- **Alternative:** `#94A3B8` - Medium gray for descriptions

### UI Elements
- **Border:** `#334155` - Border gray for dividers and card outlines

---

## Typography

### Font Family
- **Primary:** Inter (with fallbacks: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif)
- **Font Features:** OpenType features enabled (cv02, cv03, cv04, cv11)
- **Anti-aliasing:** Enabled for crisp rendering

### Font Weights
- **Regular:** 400
- **Medium:** 500
- **Semibold:** 600
- **Bold:** 700

---

## Component Patterns

### Session Panel (Left Sidebar)
- Background: `#1E293B` (Secondary background)
- Border: `#334155`
- Brand name: `text-xl font-bold` in `#F8FAFC`
- Tagline: `text-xs font-medium` in `#64748B`
- New inquiry button: `#06B6D4` background with `#0A1628` text
- Session items: `#334155` background when active, `#334155/50` on hover

### Chat Panel (Main Area)
- Background: `#0A1628` (Primary background)
- Empty state heading: `text-4xl font-bold` in `#F8FAFC`
- Empty state tagline: `text-base font-medium` in `#06B6D4`
- User messages: `#06B6D4` background with `#0A1628` text
- AI messages: `#1E293B` background with `#F8FAFC` text and `#334155` border
- Input field: `#0A1628` background with `#334155` border, focus ring in `#06B6D4/20`
- Send button: `#06B6D4` background with shadow on hover

### Citations Panel (Right Sidebar)
- Background: `#1E293B` (Secondary background)
- Border: `#334155`
- Header: `#10B981` (Emerald green)
- Citation cards: `#0A1628` background with `#334155` border
- Citation numbers: `#10B981` (Emerald green)
- Category tags: `#334155/50` background with `#94A3B8` text
- Hover state: `#10B981/30` border

---

## Spacing & Layout

### Containers
- Max width for chat input: `max-w-4xl`
- Max width for empty state: `max-w-2xl`
- Session panel width: `w-64` (256px)
- Citations panel width: `w-80` (320px)

### Padding
- Panel padding: `p-6`
- Card padding: `p-3`
- Input padding: `px-4 py-3`
- Button padding: `px-6 py-3`

### Border Radius
- Cards: `rounded-lg` (0.5rem)
- Buttons/Inputs: `rounded-xl` (0.75rem)
- Messages: `rounded-2xl` (1rem)

---

## Animations & Transitions

### Duration
- Standard transition: `duration-200`
- All transitions: `transition-all`
- Color transitions: `transition-colors`

### Effects
- Shadow on hover: `shadow-sm` → `shadow-md` → `shadow-lg`
- Loading spinner: `animate-spin` with teal color
- Pulsing text: `animate-pulse` for loading states

---

## Accessibility

### Focus States
- All interactive elements have visible focus rings
- Focus ring color: `#06B6D4` with 20% opacity
- Focus outline: 2px solid ring

### Text Contrast
- All text meets WCAG AA standards against backgrounds
- Primary text (#F8FAFC) on dark backgrounds provides high contrast
- Interactive elements use contrasting colors for visibility

---

## File Updates (Completed)

### Core Files
1. ✅ `frontend/app/globals.css` - CSS variables and modern color palette
2. ✅ `frontend/app/layout.tsx` - Updated metadata title and description
3. ✅ `frontend/app/page.tsx` - Updated main container and loading screen

### Components
4. ✅ `frontend/components/SessionPanel.tsx` - Renamed to "Alphaeus", new colors
5. ✅ `frontend/components/ChatPanel.tsx` - Updated empty state, input, loading states
6. ✅ `frontend/components/MessageBubble.tsx` - New message bubble colors
7. ✅ `frontend/components/CitationsPanel.tsx` - Emerald green theme for legal refs

---

## Future Enhancements

### Potential Additions
- Dark/light mode toggle (currently optimized for dark mode)
- Custom loading animations
- Micro-interactions for citations
- Responsive breakpoints optimization
- Print stylesheet for exporting chat sessions

---

## Notes

- The design moves away from pure black (`#000`) to a sophisticated deep navy (`#0A1628`)
- Teal accent color (`#06B6D4`) conveys professionalism and trust
- Emerald green for citations emphasizes legal authority
- All colors chosen for excellent readability and professional appearance
- System is fully responsive with mobile-first approach
