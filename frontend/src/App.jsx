import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { fetchListings } from "./features/listings/listingsSlice";
import { formatPrice, humanizeListedDate } from "./format";

function BudgetFilter({ value, onChange }) {
  return (
    <label>
      Target Budget:{" "}
      <input
        type="text"
        inputMode="numeric"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </label>
  );
}

function PriceFilter({ minPrice, maxPrice, onMin, onMax }) {
  return (
    <div>
      <label>
        Min Price:{" "}
        <input
          type="text"
          inputMode="numeric"
          value={minPrice}
          onChange={(e) => onMin(e.target.value)}
        />
      </label>{" "}
      <label>
        Max Price:{" "}
        <input
          type="text"
          inputMode="numeric"
          value={maxPrice}
          onChange={(e) => onMax(e.target.value)}
        />
      </label>
    </div>
  );
}

function BedsBathsFilter({ minBeds, minBaths, onMinBeds, onMinBaths }) {
  return (
    <div>
      <label>
        Min Beds:{" "}
        <input
          type="text"
          inputMode="numeric"
          value={minBeds}
          onChange={(e) => onMinBeds(e.target.value)}
        />
      </label>{" "}
      <label>
        Min Baths:{" "}
        <input
          type="text"
          inputMode="numeric"
          value={minBaths}
          onChange={(e) => onMinBaths(e.target.value)}
        />
      </label>
    </div>
  );
}

function LocationFilter({ city, state, zip, onCity, onState, onZip }) {
  return (
    <div>
      <label>
        City:{" "}
        <input type="text" value={city} onChange={(e) => onCity(e.target.value)} />
      </label>{" "}
      <label>
        State:{" "}
        <input type="text" value={state} onChange={(e) => onState(e.target.value)} />
      </label>{" "}
      <label>
        ZIP:{" "}
        <input type="text" value={zip} onChange={(e) => onZip(e.target.value)} />
      </label>
    </div>
  );
}

function ListingCard({ listing }) {
  return (
    <li>
      <div>{listing.address}</div>
      <div>
        {listing.city}, {listing.state} {listing.zip}
      </div>
      <div>
        {formatPrice(listing.price)} &middot; {listing.bedrooms} bd / {listing.bathrooms} ba &middot;{" "}
        {listing.sqft.toLocaleString("en-US")} sqft
      </div>
      <div>{listing.description}</div>
      <div>
        <small>Listed {humanizeListedDate(listing.listedDate)}</small>
        <small>{listing.relevance != null && `. ${Math.round(listing.relevance * 100)}% match`}</small>
      </div>
    </li>
  );
}

function Results() {
  const dispatch = useDispatch();
  const { items, total, page, pageSize, lastFilters, status, error } = useSelector(
    (s) => s.listings,
  );

  if (status === "idle") return null;
  if (status === "loading") return <p>Loading...</p>;
  if (status === "failed") return <p>ERROR: {error}</p>;

  const pages = Math.max(1, Math.ceil(total / pageSize));
  const atFirst = page === 0;
  const atLast = page >= pages - 1;

  const pageNavigation = <>
      <button
        disabled={atFirst}
        onClick={() => dispatch(fetchListings({ filters: lastFilters, page: page - 1 }))}
      >
        Previous Page
      </button>{" "}
      <button
        disabled={atLast}
        onClick={() => dispatch(fetchListings({ filters: lastFilters, page: page + 1 }))}
      >
        Next Page
      </button>
  </>

  return (
    <section>
      <p>
        {total} result{total === 1 ? "" : "s"} &mdash; page {page + 1} of {pages}
      </p>
      {pageNavigation}
      <ul>
        {items.map((listing) => (
          <ListingCard key={`${listing.source}-${listing.id}`} listing={listing} />
        ))}
      </ul>
      {pageNavigation}
    </section>
  );
}

export default function App() {
  const dispatch = useDispatch();
  const [targetBudget, setTargetBudget] = useState("");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [minBeds, setMinBeds] = useState("");
  const [minBaths, setMinBaths] = useState("");
  const [city, setCity] = useState("");
  const [state, setState] = useState("");
  const [zip, setZip] = useState("");

  const filters = { targetBudget, minPrice, maxPrice, minBeds, minBaths, city, state, zip };

  return (
    <main>
      <h1>Listings</h1>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          dispatch(fetchListings({ filters }));
        }}
      >
        <BudgetFilter value={targetBudget} onChange={setTargetBudget} />
        <PriceFilter minPrice={minPrice} maxPrice={maxPrice} onMin={setMinPrice} onMax={setMaxPrice} />
        <BedsBathsFilter
          minBeds={minBeds}
          minBaths={minBaths}
          onMinBeds={setMinBeds}
          onMinBaths={setMinBaths}
        />
        <LocationFilter
          city={city}
          state={state}
          zip={zip}
          onCity={setCity}
          onState={setState}
          onZip={setZip}
        />
        <button type="submit">Search</button>
      </form>
      <Results />
    </main>
  );
}
