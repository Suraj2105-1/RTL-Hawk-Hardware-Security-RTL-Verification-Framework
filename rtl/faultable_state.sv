// ==============================================================================
// Module: faultable_state
// Description: Controllable hardware fault-injection wrapper for state registers.
// Supports single-bit bit-flip, stuck-at-0, and stuck-at-1 fault models.
// ==============================================================================

module faultable_state (
    input  logic [7:0] state_in,
    input  logic       fault_enable,
    input  logic [1:0] fault_type, // 2'b00: Normal/Passthrough, 2'b01: Bit-flip, 2'b10: Stuck-at-0, 2'b11: Stuck-at-1
    input  logic [2:0] fault_bit,
    output logic [7:0] state_out
);

always_comb begin
    state_out = state_in;

    if (fault_enable) begin
        case (fault_type)
            2'b01: begin // Bit-flip
                state_out[fault_bit] = ~state_in[fault_bit];
            end
            2'b10: begin // Stuck-at-0
                state_out[fault_bit] = 1'b0;
            end
            2'b11: begin // Stuck-at-1
                state_out[fault_bit] = 1'b1;
            end
            default: begin // Passthrough / No fault
                state_out = state_in;
            end
        endcase
    end
end

endmodule
