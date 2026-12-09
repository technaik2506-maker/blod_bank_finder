import { apiAdminService } from './api/adminService';
import { apiAuthService } from './api/authService';
import { apiSearchService } from './api/searchService';
import { apiStaffService } from './api/staffService';
import { mockAdminService } from './mock/adminService';
import { mockAuthService } from './mock/authService';
import { mockSearchService } from './mock/searchService';
import { mockStaffService } from './mock/staffService';

// Production NEVER uses mock services; dev mock mode requires explicit VITE_USE_MOCK_DATA=true.
export const IS_MOCK_MODE =
  import.meta.env.DEV && import.meta.env.VITE_USE_MOCK_DATA === 'true';

export const searchService = IS_MOCK_MODE ? mockSearchService : apiSearchService;
export const authService = IS_MOCK_MODE ? mockAuthService : apiAuthService;
export const staffService = IS_MOCK_MODE ? mockStaffService : apiStaffService;
export const adminService = IS_MOCK_MODE ? mockAdminService : apiAdminService;
