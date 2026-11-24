import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";

export const fetchListings = createAsyncThunk(
  "listings/fetch",
  async ({ filters = {}, page = 0, count = 5 } = {}) => {
    const params = new URLSearchParams();
    if (filters.targetBudget) params.set("targetBudget", filters.targetBudget);
    if (filters.minPrice) params.set("minPrice", filters.minPrice);
    if (filters.maxPrice) params.set("maxPrice", filters.maxPrice);
    if (filters.minBeds) params.set("minBedrooms", filters.minBeds);
    if (filters.minBaths) params.set("minBathrooms", filters.minBaths);
    if (filters.city) params.set("city", filters.city);
    if (filters.state) params.set("state", filters.state);
    if (filters.zip) params.set("zip", filters.zip);
    params.set("page", String(page));
    params.set("count", String(count));
    const res = await fetch(`/api/listings?${params.toString()}`);
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || `Request failed: ${res.status}`);
    }
    return await res.json();
  },
);

const initialState = {
  items: [],
  total: 0,
  page: 0,
  pageSize: 5,
  lastFilters: {},
  status: "idle",
  error: null,
};

const listingsSlice = createSlice({
  name: "listings",
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchListings.pending, (state) => {
        state.status = "loading";
        state.error = null;
      })
      .addCase(fetchListings.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.items = action.payload.items;
        state.total = action.payload.total;
        state.page = action.payload.page;
        state.lastFilters = action.meta.arg.filters ?? {};
      })
      .addCase(fetchListings.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message;
      });
  },
});

export default listingsSlice.reducer;
