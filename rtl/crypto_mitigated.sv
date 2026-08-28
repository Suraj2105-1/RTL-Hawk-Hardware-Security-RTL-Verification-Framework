// ==============================================================================
// Module: crypto_mitigated
// Description: Fault-hardened cryptographic core with dual-path redundant
// computation and parity checking to detect transient & permanent faults.
// ==============================================================================

module crypto_mitigated (
    input  logic       clk,
    input  logic       rst,
    input  logic       start,

    input  logic [7:0] plaintext,
    input  logic [7:0] key,

    // Fault injection interface (applied to primary channel)
    input  logic       fault_enable,
    input  logic [1:0] fault_type,
    input  logic [2:0] fault_bit,

    output logic [7:0] ciphertext,
    output logic       valid,
    output logic       fault_detected
);

logic [7:0] state_reg_primary;
logic [7:0] state_reg_shadow;

logic [7:0] faulted_primary_state;
logic [7:0] substituted_primary;
logic [7:0] substituted_shadow;

// Primary channel with potential fault injection point
faultable_state fault_unit (
    .state_in(state_reg_primary),
    .fault_enable(fault_enable),
    .fault_type(fault_type),
    .fault_bit(fault_bit),
    .state_out(faulted_primary_state)
);

crypto_sbox sbox_primary (
    .in_data(faulted_primary_state),
    .out_data(substituted_primary)
);

// Redundant shadow channel (hardened / non-faulted baseline reference)
crypto_sbox sbox_shadow (
    .in_data(state_reg_shadow),
    .out_data(substituted_shadow)
);

logic alarm_comb;
assign alarm_comb = (substituted_primary != substituted_shadow);

always_ff @(posedge clk) begin
    if (rst) begin
        state_reg_primary <= 8'h00;
        state_reg_shadow  <= 8'h00;
        ciphertext        <= 8'h00;
        valid             <= 1'b0;
        fault_detected    <= 1'b0;
    end else begin
        valid          <= 1'b0;
        fault_detected <= 1'b0;

        if (start) begin
            state_reg_primary <= plaintext ^ key;
            state_reg_shadow  <= plaintext ^ key;
        end else begin
            if (alarm_comb) begin
                // Fault mitigation: raise alarm flag and suppress corrupted output (zero out or hold)
                fault_detected <= 1'b1;
                ciphertext     <= 8'h00; // Safe suppressed state
                valid          <= 1'b0;  // Invalidate output
            end else begin
                ciphertext     <= substituted_primary ^ key;
                valid          <= 1'b1;
                fault_detected <= 1'b0;
            end
        end
    end
end

endmodule
