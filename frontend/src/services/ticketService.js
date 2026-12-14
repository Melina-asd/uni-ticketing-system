import { makeMockTicketService } from './mockTicketService.js';
import { authService } from './authService.js';
import { browserStorage, directory } from './directoryService.js';

// Replace this adapter with a FastAPI implementation after agreeing on the contract.
export const ticketService = makeMockTicketService(browserStorage, authService.getAccount, directory);
