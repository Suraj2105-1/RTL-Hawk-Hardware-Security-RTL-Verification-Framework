// ==============================================================================
// Module: crypto_core
// Description: Core cryptographic datapath featuring key mixing, state register,
// fault injection hooks, nonlinear substitution, and output mixing.
// ==============================================================================

module crypto_core (
    input  logic       clk,
    input  logic       rst,
    input  logic       start,

    input  logic [7:0] plaintext,
    input  logic [7:0] key,

    // Fault injection interface
    input  logic       fault_enable,
    input  logic [1:0] fault_type, // 01: bit-flip, 10: stuck-0, 11: stuck-1
    input  logic [2:0] fault_bit,

    output logic [7:0] state_reg_out,
    output logic [7:0] substituted_out,
    output logic [7:0] ciphertext,
    output logic       valid
);

logic [7:0] state_reg;
logic [7:0] faulted_state;
logic [7:0] substituted;

// Faultable state injection unit
faultable_state fault_unit (
    .state_in(state_reg),
    .fault_enable(fault_enable),
    .fault_type(fault_type),
    .fault_bit(fault_bit),
    .state_out(faulted_state)
);

// Cryptographic S-box primitive
crypto_sbox sbox (
    .in_data(faulted_state),
    .out_data(substituted)
);

// Expose internal probe signals for switching activity and verification
assign state_reg_out   = state_reg;
assign substituted_out = substituted;

always_ff @(posedge clk) begin
    if (rst) begin
        state_reg  <= 8'h00;
        ciphertext <= 8'h00;
        valid      <= 1'b0;
    end else begin
        valid <= 1'b0;

        if (start) begin
            state_reg <= plaintext ^ key;
        end else begin
            ciphertext <= substituted ^ key;
            valid      <= 1'b1;
        end
    end
end

endmodule
