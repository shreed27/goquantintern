use anchor_lang::prelude::*;
use anchor_spl::token::{self, Token, TokenAccount, Transfer};

declare_id!("8FBjmAz78mXgi2ZuQJSMx1H9nxrUd6kqxEDtZBqTUZhz");

#[program]
pub mod collateral_vault {
    use super::*;

    /// Initialize a new collateral vault for a user
    pub fn initialize_vault(ctx: Context<InitializeVault>) -> Result<()> {
        let vault = &mut ctx.accounts.vault;
        vault.owner = ctx.accounts.user.key();
        vault.token_account = ctx.accounts.vault_token_account.key();
        vault.total_balance = 0;
        vault.locked_balance = 0;
        vault.available_balance = 0;
        vault.total_deposited = 0;
        vault.total_withdrawn = 0;
        vault.created_at = Clock::get()?.unix_timestamp;
        vault.bump = ctx.bumps.vault;

        emit!(VaultInitialized {
            user: ctx.accounts.user.key(),
            vault: vault.key(),
            timestamp: vault.created_at,
        });

        Ok(())
    }

    /// Deposit USDT collateral into the vault
    pub fn deposit(ctx: Context<Deposit>, amount: u64) -> Result<()> {
        require!(amount > 0, ErrorCode::InvalidAmount);
        require!(
            amount.checked_add(ctx.accounts.vault.total_balance).is_some(),
            ErrorCode::Overflow
        );

        // Transfer USDT from user to vault using Cross-Program Invocation (CPI)
        token::transfer(
            CpiContext::new(
                ctx.accounts.token_program.to_account_info(),
                Transfer {
                    from: ctx.accounts.user_token_account.to_account_info(),
                    to: ctx.accounts.vault_token_account.to_account_info(),
                    authority: ctx.accounts.user.to_account_info(),
                },
            ),
            amount,
        )?;

        // Update vault state atomically
        let vault = &mut ctx.accounts.vault;
        vault.total_balance = vault
            .total_balance
            .checked_add(amount)
            .ok_or(ErrorCode::Overflow)?;
        vault.available_balance = vault
            .available_balance
            .checked_add(amount)
            .ok_or(ErrorCode::Overflow)?;
        vault.total_deposited = vault
            .total_deposited
            .checked_add(amount)
            .ok_or(ErrorCode::Overflow)?;

        // Emit event for off-chain indexing
        emit!(DepositEvent {
            user: ctx.accounts.user.key(),
            vault: vault.key(),
            amount,
            new_balance: vault.total_balance,
            available_balance: vault.available_balance,
            timestamp: Clock::get()?.unix_timestamp,
        });

        Ok(())
    }

    /// Withdraw collateral from the vault
    /// Requires: sufficient available balance, no open positions (checked off-chain)
    pub fn withdraw(ctx: Context<Withdraw>, amount: u64) -> Result<()> {
        require!(amount > 0, ErrorCode::InvalidAmount);
        
        // Verify ownership and check balance
        {
            let vault = &ctx.accounts.vault;
            require!(vault.owner == ctx.accounts.user.key(), ErrorCode::Unauthorized);
            require!(
                vault.available_balance >= amount,
                ErrorCode::InsufficientBalance
            );
        }

        // Transfer USDT from vault to user using CPI
        {
            let vault = &ctx.accounts.vault;
            let seeds = &[
                b"vault",
                vault.owner.as_ref(),
                &[vault.bump],
            ];
            let signer = &[&seeds[..]];
            
            let vault_token_account_info = ctx.accounts.vault_token_account.to_account_info();
            let vault_authority_info = vault.to_account_info();

            token::transfer(
                CpiContext::new_with_signer(
                    ctx.accounts.token_program.to_account_info(),
                    Transfer {
                        from: vault_token_account_info,
                        to: ctx.accounts.user_token_account.to_account_info(),
                        authority: vault_authority_info,
                    },
                    signer,
                ),
                amount,
            )?;
        }

        // Update vault state atomically
        let vault = &mut ctx.accounts.vault;
        vault.total_balance = vault
            .total_balance
            .checked_sub(amount)
            .ok_or(ErrorCode::Underflow)?;
        vault.available_balance = vault
            .available_balance
            .checked_sub(amount)
            .ok_or(ErrorCode::Underflow)?;
        vault.total_withdrawn = vault
            .total_withdrawn
            .checked_add(amount)
            .ok_or(ErrorCode::Overflow)?;

        emit!(WithdrawEvent {
            user: ctx.accounts.user.key(),
            vault: vault.key(),
            amount,
            new_balance: vault.total_balance,
            available_balance: vault.available_balance,
            timestamp: Clock::get()?.unix_timestamp,
        });

        Ok(())
    }

    /// Lock collateral for margin requirement (called by position manager via CPI)
    pub fn lock_collateral(ctx: Context<LockCollateral>, amount: u64) -> Result<()> {
        require!(amount > 0, ErrorCode::InvalidAmount);
        
        // Verify caller is authorized program
        let vault_authority = &ctx.accounts.vault_authority;
        require!(
            vault_authority.authorized_programs.contains(&ctx.accounts.caller_program.key()),
            ErrorCode::UnauthorizedProgram
        );

        let vault = &mut ctx.accounts.vault;
        
        // Check sufficient available balance
        require!(
            vault.available_balance >= amount,
            ErrorCode::InsufficientBalance
        );

        // Lock the collateral
        vault.locked_balance = vault
            .locked_balance
            .checked_add(amount)
            .ok_or(ErrorCode::Overflow)?;
        vault.available_balance = vault
            .available_balance
            .checked_sub(amount)
            .ok_or(ErrorCode::Underflow)?;

        emit!(LockCollateralEvent {
            user: vault.owner,
            vault: vault.key(),
            amount,
            locked_balance: vault.locked_balance,
            available_balance: vault.available_balance,
            timestamp: Clock::get()?.unix_timestamp,
        });

        Ok(())
    }

    /// Unlock collateral when position is closed (called by position manager via CPI)
    pub fn unlock_collateral(ctx: Context<UnlockCollateral>, amount: u64) -> Result<()> {
        require!(amount > 0, ErrorCode::InvalidAmount);
        
        // Verify caller is authorized program
        let vault_authority = &ctx.accounts.vault_authority;
        require!(
            vault_authority.authorized_programs.contains(&ctx.accounts.caller_program.key()),
            ErrorCode::UnauthorizedProgram
        );

        let vault = &mut ctx.accounts.vault;
        
        // Check sufficient locked balance
        require!(
            vault.locked_balance >= amount,
            ErrorCode::InsufficientLockedBalance
        );

        // Unlock the collateral
        vault.locked_balance = vault
            .locked_balance
            .checked_sub(amount)
            .ok_or(ErrorCode::Underflow)?;
        vault.available_balance = vault
            .available_balance
            .checked_add(amount)
            .ok_or(ErrorCode::Overflow)?;

        emit!(UnlockCollateralEvent {
            user: vault.owner,
            vault: vault.key(),
            amount,
            locked_balance: vault.locked_balance,
            available_balance: vault.available_balance,
            timestamp: Clock::get()?.unix_timestamp,
        });

        Ok(())
    }

    /// Transfer collateral between vaults (for settlements/liquidations)
    /// Only callable by authorized programs
    pub fn transfer_collateral(
        ctx: Context<TransferCollateral>,
        amount: u64,
    ) -> Result<()> {
        require!(amount > 0, ErrorCode::InvalidAmount);
        
        // Verify caller is authorized program
        let vault_authority = &ctx.accounts.vault_authority;
        require!(
            vault_authority.authorized_programs.contains(&ctx.accounts.caller_program.key()),
            ErrorCode::UnauthorizedProgram
        );

        // Check sufficient available balance in source vault
        {
            let from_vault = &ctx.accounts.from_vault;
            require!(
                from_vault.available_balance >= amount,
                ErrorCode::InsufficientBalance
            );
        }

        // Transfer tokens using CPI
        {
            let from_vault = &ctx.accounts.from_vault;
            let seeds = &[
                b"vault",
                from_vault.owner.as_ref(),
                &[from_vault.bump],
            ];
            let signer = &[&seeds[..]];
            
            let from_vault_token_account_info = ctx.accounts.from_vault_token_account.to_account_info();
            let from_vault_authority_info = from_vault.to_account_info();

            token::transfer(
                CpiContext::new_with_signer(
                    ctx.accounts.token_program.to_account_info(),
                    Transfer {
                        from: from_vault_token_account_info,
                        to: ctx.accounts.to_vault_token_account.to_account_info(),
                        authority: from_vault_authority_info,
                    },
                    signer,
                ),
                amount,
            )?;
        }

        // Update source vault state
        let from_vault = &mut ctx.accounts.from_vault;
        from_vault.total_balance = from_vault
            .total_balance
            .checked_sub(amount)
            .ok_or(ErrorCode::Underflow)?;
        from_vault.available_balance = from_vault
            .available_balance
            .checked_sub(amount)
            .ok_or(ErrorCode::Underflow)?;

        // Update destination vault state
        let to_vault = &mut ctx.accounts.to_vault;
        to_vault.total_balance = to_vault
            .total_balance
            .checked_add(amount)
            .ok_or(ErrorCode::Overflow)?;
        to_vault.available_balance = to_vault
            .available_balance
            .checked_add(amount)
            .ok_or(ErrorCode::Overflow)?;

        emit!(TransferCollateralEvent {
            from_user: from_vault.owner,
            to_user: to_vault.owner,
            from_vault: from_vault.key(),
            to_vault: to_vault.key(),
            amount,
            timestamp: Clock::get()?.unix_timestamp,
        });

        Ok(())
    }

    /// Initialize vault authority (admin function)
    pub fn initialize_authority(
        ctx: Context<InitializeAuthority>,
        authorized_programs: Vec<Pubkey>,
    ) -> Result<()> {
        let authority = &mut ctx.accounts.vault_authority;
        authority.authorized_programs = authorized_programs;
        authority.bump = ctx.bumps.vault_authority;

        Ok(())
    }
}

// Account Structures

#[account]
pub struct CollateralVault {
    pub owner: Pubkey,
    pub token_account: Pubkey,
    pub total_balance: u64,
    pub locked_balance: u64,
    pub available_balance: u64, // total - locked
    pub total_deposited: u64,
    pub total_withdrawn: u64,
    pub created_at: i64,
    pub bump: u8,
}

#[account]
pub struct VaultAuthority {
    pub authorized_programs: Vec<Pubkey>, // Programs that can lock/unlock
    pub bump: u8,
}

// Context Structures

#[derive(Accounts)]
pub struct InitializeVault<'info> {
    #[account(mut)]
    pub user: Signer<'info>,
    
    #[account(
        init,
        payer = user,
        space = 8 + CollateralVault::LEN,
        seeds = [b"vault", user.key().as_ref()],
        bump
    )]
    pub vault: Account<'info, CollateralVault>,
    
    #[account(mut)]
    pub vault_token_account: Account<'info, TokenAccount>,
    
    pub token_program: Program<'info, Token>,
    pub system_program: Program<'info, System>,
    pub rent: Sysvar<'info, Rent>,
}

#[derive(Accounts)]
pub struct Deposit<'info> {
    #[account(mut)]
    pub user: Signer<'info>,
    
    #[account(
        mut,
        seeds = [b"vault", user.key().as_ref()],
        bump = vault.bump,
    )]
    pub vault: Account<'info, CollateralVault>,
    
    #[account(mut)]
    pub user_token_account: Account<'info, TokenAccount>,
    
    #[account(mut)]
    pub vault_token_account: Account<'info, TokenAccount>,
    
    pub token_program: Program<'info, Token>,
}

#[derive(Accounts)]
pub struct Withdraw<'info> {
    #[account(mut)]
    pub user: Signer<'info>,
    
    #[account(
        mut,
        seeds = [b"vault", user.key().as_ref()],
        bump = vault.bump,
    )]
    pub vault: Account<'info, CollateralVault>,
    
    #[account(mut)]
    pub vault_token_account: Account<'info, TokenAccount>,
    
    #[account(mut)]
    pub user_token_account: Account<'info, TokenAccount>,
    
    pub token_program: Program<'info, Token>,
}

#[derive(Accounts)]
pub struct LockCollateral<'info> {
    pub caller_program: Signer<'info>,
    
    #[account(
        seeds = [b"authority"],
        bump = vault_authority.bump,
    )]
    pub vault_authority: Account<'info, VaultAuthority>,
    
    #[account(mut)]
    pub vault: Account<'info, CollateralVault>,
}

#[derive(Accounts)]
pub struct UnlockCollateral<'info> {
    pub caller_program: Signer<'info>,
    
    #[account(
        seeds = [b"authority"],
        bump = vault_authority.bump,
    )]
    pub vault_authority: Account<'info, VaultAuthority>,
    
    #[account(mut)]
    pub vault: Account<'info, CollateralVault>,
}

#[derive(Accounts)]
pub struct TransferCollateral<'info> {
    pub caller_program: Signer<'info>,
    
    #[account(
        seeds = [b"authority"],
        bump = vault_authority.bump,
    )]
    pub vault_authority: Account<'info, VaultAuthority>,
    
    #[account(mut)]
    pub from_vault: Account<'info, CollateralVault>,
    
    #[account(mut)]
    pub to_vault: Account<'info, CollateralVault>,
    
    #[account(mut)]
    pub from_vault_token_account: Account<'info, TokenAccount>,
    
    #[account(mut)]
    pub to_vault_token_account: Account<'info, TokenAccount>,
    
    pub token_program: Program<'info, Token>,
}

#[derive(Accounts)]
pub struct InitializeAuthority<'info> {
    #[account(mut)]
    pub admin: Signer<'info>,
    
    #[account(
        init,
        payer = admin,
        space = 8 + VaultAuthority::LEN,
        seeds = [b"authority"],
        bump
    )]
    pub vault_authority: Account<'info, VaultAuthority>,
    
    pub system_program: Program<'info, System>,
    pub rent: Sysvar<'info, Rent>,
}

// Account size constants
impl CollateralVault {
    pub const LEN: usize = 32 + // owner
        32 + // token_account
        8 + // total_balance
        8 + // locked_balance
        8 + // available_balance
        8 + // total_deposited
        8 + // total_withdrawn
        8 + // created_at
        1; // bump
}

impl VaultAuthority {
    pub const LEN: usize = 4 + (32 * 10) + // authorized_programs (max 10 programs)
        1; // bump
}

// Events

#[event]
pub struct VaultInitialized {
    pub user: Pubkey,
    pub vault: Pubkey,
    pub timestamp: i64,
}

#[event]
pub struct DepositEvent {
    pub user: Pubkey,
    pub vault: Pubkey,
    pub amount: u64,
    pub new_balance: u64,
    pub available_balance: u64,
    pub timestamp: i64,
}

#[event]
pub struct WithdrawEvent {
    pub user: Pubkey,
    pub vault: Pubkey,
    pub amount: u64,
    pub new_balance: u64,
    pub available_balance: u64,
    pub timestamp: i64,
}

#[event]
pub struct LockCollateralEvent {
    pub user: Pubkey,
    pub vault: Pubkey,
    pub amount: u64,
    pub locked_balance: u64,
    pub available_balance: u64,
    pub timestamp: i64,
}

#[event]
pub struct UnlockCollateralEvent {
    pub user: Pubkey,
    pub vault: Pubkey,
    pub amount: u64,
    pub locked_balance: u64,
    pub available_balance: u64,
    pub timestamp: i64,
}

#[event]
pub struct TransferCollateralEvent {
    pub from_user: Pubkey,
    pub to_user: Pubkey,
    pub from_vault: Pubkey,
    pub to_vault: Pubkey,
    pub amount: u64,
    pub timestamp: i64,
}

// Error Codes

#[error_code]
pub enum ErrorCode {
    #[msg("Invalid amount")]
    InvalidAmount,
    #[msg("Insufficient balance")]
    InsufficientBalance,
    #[msg("Insufficient locked balance")]
    InsufficientLockedBalance,
    #[msg("Unauthorized access")]
    Unauthorized,
    #[msg("Unauthorized program")]
    UnauthorizedProgram,
    #[msg("Integer overflow")]
    Overflow,
    #[msg("Integer underflow")]
    Underflow,
}

