#!/usr/bin/env python3
"""
Solana Vault MCP - stdio Protocol Entry Point
Run this file to start the Solana Vault MCP server using stdio protocol
"""
import asyncio
import json
import sys
import os
import logging
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from app.services.solana_wallet import initialize_wallet

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MCPServer:
    """MCP Server using stdio protocol"""
    
    def __init__(self):
        self.tools = {
            "wallet_info": {
                "name": "wallet_info",
                "description": "Get wallet information including address, network, and balance",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            },
            "wallet_balance": {
                "name": "wallet_balance",
                "description": "Get SOL balance of the wallet",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            },
            "wallet_transfer": {
                "name": "wallet_transfer",
                "description": "Transfer SOL to another wallet",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "recipient": {
                            "type": "string",
                            "description": "Recipient wallet address"
                        },
                        "amount": {
                            "type": "number",
                            "description": "Amount of SOL to transfer"
                        }
                    },
                    "required": ["recipient", "amount"]
                }
            },
            "wallet_transactions": {
                "name": "wallet_transactions",
                "description": "Get recent transactions for the wallet",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "limit": {
                            "type": "number",
                            "description": "Number of transactions to retrieve (default: 10)"
                        }
                    },
                    "required": []
                }
            },
            "wallet_token_balance": {
                "name": "wallet_token_balance",
                "description": "Get token balance for a specific token",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "token_mint": {
                            "type": "string",
                            "description": "Token mint address"
                        }
                    },
                    "required": ["token_mint"]
                }
            }
        }
        
    async def handle_request(self, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Handle incoming MCP request"""
        try:
            method = request.get("method")
            params = request.get("params", {})
            request_id = request.get("id")
            
            logger.info(f"Received request: {method}")
            
            if method == "initialize":
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {
                            "tools": {}
                        },
                        "serverInfo": {
                            "name": "solana-vault-mcp",
                            "version": "1.0.0"
                        }
                    }
                }
            
            elif method == "tools/list":
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "tools": list(self.tools.values())
                    }
                }
            
            elif method == "tools/call":
                tool_name = params.get("name")
                arguments = params.get("arguments", {})
                
                if tool_name not in self.tools:
                    return {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "error": {
                            "code": -32601,
                            "message": f"Unknown tool: {tool_name}"
                        }
                    }
                
                result = await self.execute_tool(tool_name, arguments)
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(result, indent=2)
                            }
                        ]
                    }
                }
            
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32601,
                        "message": f"Method not found: {method}"
                    }
                }
        
        except Exception as e:
            logger.error(f"Error handling request: {e}", exc_info=True)
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "error": {
                    "code": -32603,
                    "message": str(e)
                }
            }
    
    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool with given arguments"""
        from app.services.solana_wallet import get_wallet
        
        wallet = get_wallet()
        
        if tool_name == "wallet_info":
            return {
                "address": wallet.public_key,
                "network": wallet.network,
                "network_version": wallet.network_version['result']['solana-core'],
                "balance": wallet.get_balance()
            }
        
        elif tool_name == "wallet_balance":
            balance = wallet.get_balance()
            return {
                "balance": balance,
                "currency": "SOL",
                "address": wallet.public_key
            }
        
        elif tool_name == "wallet_transfer":
            recipient = arguments.get("recipient")
            amount = float(arguments.get("amount", 0))
            
            if not recipient:
                raise ValueError("recipient is required")
            if amount <= 0:
                raise ValueError("amount must be greater than 0")
            
            signature = wallet.transfer_sol(recipient, amount)
            return {
                "success": True,
                "signature": signature,
                "amount": amount,
                "recipient": recipient,
                "explorer_url": f"https://explorer.solana.com/tx/{signature}?cluster={wallet.network}"
            }
        
        elif tool_name == "wallet_transactions":
            limit = int(arguments.get("limit", 10))
            if limit <= 0 or limit > 100:
                limit = 10
            
            transactions = wallet.get_recent_transactions(limit=limit)
            return {
                "transactions": transactions,
                "count": len(transactions),
                "address": wallet.public_key
            }
        
        elif tool_name == "wallet_token_balance":
            token_mint = arguments.get("token_mint")
            if not token_mint:
                raise ValueError("token_mint is required")
            
            token_data = wallet.get_token_balance(token_mint)
            return {
                "token_mint": token_mint,
                "balance": token_data.get("ui_amount", 0),
                "raw_balance": token_data.get("amount", "0"),
                "decimals": token_data.get("decimals", 0),
                "address": wallet.public_key
            }
        
        else:
            raise ValueError(f"Unknown tool: {tool_name}")
    
    async def run(self):
        """Run the MCP server"""
        logger.info("Starting Solana Vault MCP server (stdio protocol)")
        
        # Initialize wallet
        private_key = os.environ.get("SOLANA_PRIVATE_KEY")
        rpc_url = os.environ.get("RPC_URL", "https://api.devnet.solana.com")
        
        if not private_key:
            logger.warning("No SOLANA_PRIVATE_KEY provided. Wallet not initialized.")
            logger.info("You can still use the server, but wallet operations will fail.")
        else:
            try:
                initialize_wallet(private_key, rpc_url)
                logger.info(f"Wallet initialized with RPC: {rpc_url}")
            except Exception as e:
                logger.error(f"Failed to initialize wallet: {e}")
        
        # Read from stdin and write to stdout
        reader = asyncio.StreamReader()
        
        def stdin_reader():
            while True:
                line = sys.stdin.readline()
                if not line:
                    break
                reader.feed_data(line.encode())
            reader.feed_eof()
        
        # Start stdin reader in background
        import threading
        threading.Thread(target=stdin_reader, daemon=True).start()
        
        # Process requests
        while True:
            try:
                # Read a line from stdin
                line = await reader.readline()
                if not line:
                    break
                
                line = line.decode().strip()
                if not line:
                    continue
                
                # Parse JSON request
                request = json.loads(line)
                
                # Handle the request
                response = await self.handle_request(request)
                
                # Write response to stdout
                if response:
                    sys.stdout.write(json.dumps(response) + "\n")
                    sys.stdout.flush()
            
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON: {e}")
            except Exception as e:
                logger.error(f"Error processing request: {e}", exc_info=True)

def main():
    """Main entry point"""
    load_dotenv()
    
    server = MCPServer()
    asyncio.run(server.run())

if __name__ == "__main__":
    main()