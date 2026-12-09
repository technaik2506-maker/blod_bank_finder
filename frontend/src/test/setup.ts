import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach } from 'vitest';
import { resetMockStore } from '../services/mock/mockStore';

afterEach(() => {
  cleanup();
  window.sessionStorage.clear();
  resetMockStore();
});
