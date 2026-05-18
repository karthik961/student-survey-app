import axios from "axios";

const BASE =
  (typeof process !== "undefined" && process.env && process.env.REACT_APP_API_URL)
    ? process.env.REACT_APP_API_URL
    : "http://localhost:8000";

const API = axios.create({ baseURL: BASE });

export default API;
