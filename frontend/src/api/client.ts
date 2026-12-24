import axios from 'axios';
import { hasCurrentSession } from './session';

const client = axios.create({
  baseURL: '/api',
});

client.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

client.interceptors.response.use(
  (response) => response,
  (error) => {
    const authenticationRequest = error.config?.url?.startsWith('/auth/');
    if (!authenticationRequest && (error.response?.status === 401 || (error.response?.status === 403 && !hasCurrentSession()))) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export default client;
