import { mockAdminService } from './mock/adminService';
import { mockAuthService } from './mock/authService';
import { mockSearchService } from './mock/searchService';
import { mockStaffService } from './mock/staffService';

// Phase 02 uses mock services exclusively.
// In Phase 06, real Axios service implementations will be swapped in here.
export const searchService = mockSearchService;
export const authService = mockAuthService;
export const staffService = mockStaffService;
export const adminService = mockAdminService;
