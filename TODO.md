# Phase 5: Cooperative Forward Contract Generator

While the current XAI Dashboard effectively proves the backend forecasting and AI diagnostic capabilities, we must now transition to the functional end-goal: **The Forward Contract Generator for Independent Broiler Operators**.

As per the deliverables, the next phase focuses on grouping fragmented independent farmers (Sole Proprietors, Individuals, Sdn Bhd) into aggregated cooperative blocks to negotiate strong forward contracts.

## 📝 To-Do List

### 1. Data Ingestion & Schema Expansion
- [ ] **Acquire/Mock Operator Dataset:** Ingest the new dataset containing independent broiler operator details.
- [ ] **Define Schema:** Ensure the dataset includes:
  - `Entity Name` & `Entity Type` (Individual / Sole Proprietor / Sdn Bhd)
  - `Location` (Coordinates / State / District)
  - `Production Capacity` (Estimated flock size or kg per cycle)
  - `Farm Type` (Open house vs. Closed house)
- [ ] **Integrate to Pipeline:** Merge this operator dataset into the existing data repository (`data/` folder).

### 2. Cooperative Clustering Engine 
- [ ] **Geospatial & Volume Clustering:** Implement a clustering algorithm (e.g., K-Means, DBSCAN, or simple District-based grouping) to match independent farmers who are geographically close and have overlapping harvest cycles.
- [ ] **Aggregation Logic:** Sum the expected flock sizes (`kg`) of a clustered group to hit minimum threshold volumes attractive to institutional buyers/integrators.
- [ ] **Create API Endpoint (`/cluster_farmers`):** Returns the recommended cooperative buying/selling blocks based on a farmer's coordinates.

### 3. Forward Contract Generation API
- [ ] **Calculate Locked Price:** Map the AutoGluon output (from Phase 2) to a specific optimal contract day and apply the 25th percentile conservative buffer to set the locked minimum price.
- [ ] **Determine Financial Terms:** Automatically calculate the *Recommended Credit Period* (e.g., 14/21/30 days) and *Optimal Locking Date* based on predicted volatility constraints.
- [ ] **PDF Generation Boilerplate:** Build the templating engine (e.g., ReportLab or FPDF) to map the AI outputs and clustered farmer data into a Lembaga Hasil-stampable Sales & Purchase Agreement (SPA).
- [ ] **Create API Endpoint (`/contract/generate`):** Takes the cooperative cluster ID and target date, and returns the formal SPA PDF.

### 4. Farmer-Facing UI (Streamlit Upgrade)
- [ ] **Design Farmer Dashboard:** Create a new page targeted at the end-user (the farmer).
- [ ] **Cooperative Matchmaker:** UI allowing a farmer to input their location/flock size, instantly showing which "Cooperative Block" they can join.
- [ ] **Contract Dashboard:** Display the recommended Lock-in Price, the Margin Buffer, and dynamic AutoGluon Fan Chart.
- [ ] **Download Contract Button:** One-click integration with the `/contract/generate` endpoint to download the fully legally formatted SPA.

---
*Note: This roadmap shifts the project from a macroeconomic analytical tool into a functional B2B Agri-Fintech product providing direct Agriculture Value Chain Finance (AVCF) support.*